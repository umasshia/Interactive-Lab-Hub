"""Akvar node: one box. Runs the same on the Pi and on a laptop.

    python node.py --name a                  # Pi: hold the top PiTFT button (GPIO 23)
    python node.py --name b --button key     # laptop: Enter starts, Enter stops

Hold the button, talk, let go: the clip plays on the other box. Each node
publishes to IDD/akvar/<name>/clip and plays every other node's clips.

A clip is raw sound, 16 kHz, 16-bit, mono, at most MAX_SECONDS long. Both
ends use that one format, so nothing in the message has to be parsed.

Needs MQTT_PASSWORD in the environment (the class broker's password).
The class broker is shared: anyone on it can hear these clips.
"""
import argparse
import os
import subprocess
import sys
import tempfile
import threading
import time

import paho.mqtt.client as mqtt

ROOT = "IDD/akvar"
RATE = 16000
MAX_SECONDS = 10
BYTES_PER_SECOND = RATE * 2          # 16-bit mono
MAX_BYTES = MAX_SECONDS * BYTES_PER_SECOND
MIN_BYTES = BYTES_PER_SECOND // 5    # under 0.2 s is a slip of the finger
FORMAT = ["-q", "-t", "raw", "-f", "S16_LE", "-r", str(RATE), "-c", "1"]


class Recorder:
    """arecord into a temp file. A pipe would fill up and stall on a long clip."""

    def __init__(self, device):
        self.device = device
        self.process = None
        self.path = None

    def start(self):
        handle, self.path = tempfile.mkstemp(suffix=".raw", prefix="akvar-")
        os.close(handle)
        self.process = subprocess.Popen(
            ["arecord", *FORMAT, "-d", str(MAX_SECONDS), "-D", self.device, self.path])

    def stop(self):
        self.process.terminate()
        self.process.wait()
        with open(self.path, "rb") as clip:
            data = clip.read(MAX_BYTES)
        os.unlink(self.path)
        return data[:len(data) - len(data) % 2]  # whole samples only


def play(data, device, lock):
    with lock:  # one clip at a time
        subprocess.run(["aplay", *FORMAT, "-D", device, "-"], input=data)


def pi_button():
    import board
    import digitalio
    button = digitalio.DigitalInOut(board.D23)
    button.switch_to_input(pull=digitalio.Pull.UP)
    return lambda: not button.value  # pulled up: pressed reads LOW


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--name", required=True, help="this box: a or b")
    parser.add_argument("--button", choices=["pi", "key"], default="pi")
    parser.add_argument("--mic", default="default", help="ALSA capture device (arecord -L)")
    parser.add_argument("--speaker", default="default", help="ALSA playback device (aplay -L)")
    parser.add_argument("--broker", default=os.getenv("MQTT_BROKER", "farlab.infosci.cornell.edu"))
    parser.add_argument("--port", type=int, default=1883)
    parser.add_argument("--username", default=os.getenv("MQTT_USERNAME", "idd"))
    args = parser.parse_args()

    password = os.getenv("MQTT_PASSWORD")
    if not password:
        sys.exit("Set MQTT_PASSWORD first (the class broker's password).")

    my_topic = f"{ROOT}/{args.name}/clip"
    speaker_lock = threading.Lock()

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"akvar-{args.name}")
    client.username_pw_set(args.username, password)
    client.reconnect_delay_set(min_delay=1, max_delay=10)

    def on_connect(client, userdata, flags, reason_code, properties):
        print(f"MQTT: {reason_code}", flush=True)
        client.subscribe(f"{ROOT}/+/clip", qos=1)

    def on_message(client, userdata, message):
        if message.topic == my_topic:
            return  # our own clip echoed back by the broker
        data = message.payload
        who = message.topic.split("/")[2][:16]
        if not MIN_BYTES <= len(data) <= MAX_BYTES or len(data) % 2:
            print(f"dropped a {len(data)} byte message from {who!r}", flush=True)
            return
        print(f"clip from {who!r}: {len(data) / BYTES_PER_SECOND:.1f} s, playing", flush=True)
        # Off the network thread, so a long clip cannot stall the MQTT keepalive.
        threading.Thread(target=play, args=(data, args.speaker, speaker_lock), daemon=True).start()

    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(args.broker, args.port, keepalive=30)
    client.loop_start()

    recorder = Recorder(args.mic)

    def send():
        data = recorder.stop()
        if len(data) < MIN_BYTES:
            print("too short, not sent", flush=True)
            return
        client.publish(my_topic, data, qos=1)
        print(f"clip sent: {len(data) / BYTES_PER_SECOND:.1f} s", flush=True)

    if args.button == "pi":
        pressed = pi_button()
        print("Hold the top PiTFT button and talk.", flush=True)
        was_down = False
        while True:
            down = pressed()
            if down and not was_down:
                recorder.start()
                print("recording...", flush=True)
            elif was_down and not down:
                send()
            was_down = down
            time.sleep(0.02)
    else:
        while True:
            input("Enter = start talking  ")
            recorder.start()
            input("recording... Enter = send  ")
            send()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
