"""Akvar node: one box. Runs the same on the Pi and on a laptop.

    python node.py --name a                  # Pi: PiTFT top button (GPIO 23)
    python node.py --name b --button key     # laptop: press Enter

Each node publishes to IDD/akvar/<name>/press and listens to every other
node's press topic. Chunk 2 of the plan: a press on one box prints a
line on the other. Audio and presence come in later chunks.

Needs MQTT_PASSWORD in the environment (the class broker's password).
"""
import argparse
import os
import sys
import time

import paho.mqtt.client as mqtt

ROOT = "IDD/akvar"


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
    parser.add_argument("--broker", default=os.getenv("MQTT_BROKER", "farlab.infosci.cornell.edu"))
    parser.add_argument("--port", type=int, default=1883)
    parser.add_argument("--username", default=os.getenv("MQTT_USERNAME", "idd"))
    args = parser.parse_args()

    password = os.getenv("MQTT_PASSWORD")
    if not password:
        sys.exit("Set MQTT_PASSWORD first (the class broker's password).")

    my_topic = f"{ROOT}/{args.name}/press"

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"akvar-{args.name}")
    client.username_pw_set(args.username, password)
    client.reconnect_delay_set(min_delay=1, max_delay=10)

    def on_connect(client, userdata, flags, reason_code, properties):
        print(f"MQTT: {reason_code}", flush=True)
        client.subscribe(f"{ROOT}/+/press")

    def on_message(client, userdata, message):
        if message.topic == my_topic:
            return  # our own press echoed back by the broker
        who = message.topic.split("/")[2]
        text = message.payload.decode("utf-8", errors="replace")[:80]
        print(f"press from {who}: {text}", flush=True)

    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(args.broker, args.port, keepalive=15)
    client.loop_start()

    if args.button == "pi":
        pressed = pi_button()
        print("Waiting for the top PiTFT button.", flush=True)
        was_down = False
        while True:
            down = pressed()
            if down and not was_down:
                client.publish(my_topic, time.strftime("%H:%M:%S"))
                print("press sent", flush=True)
            was_down = down
            time.sleep(0.02)
    else:
        while True:
            input("Enter = press  ")
            client.publish(my_topic, time.strftime("%H:%M:%S"))
            print("press sent", flush=True)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
