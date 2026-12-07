"""Akvar node: one box. Runs the same on the Pi and on a laptop.

    python node.py --name a                  # Pi: PiTFT buttons
    python node.py --name b --button qwiic   # Pi: Qwiic button talks
    python node.py --name b --button key     # laptop: keyboard
    python node.py --name a --button qwiic --ring --sensor   # the full box

Hold the top button, talk, let go: the clip goes to the other box. It plays
there right away if that person is at their box. If not, it waits and plays
when they come back.

Presence: with --sensor, the distance sensor says whether you are at the
box. Without it, a double tap, the GPIO 24 button (or typing h on a laptop)
switches here and away, and talking counts as being here.

The ring (--ring) glows warm white while the other person is there. It
comes on one light at a time around the circle until it is full. After
they leave its lights go out one by one around the circle, and it is dark
when they are away.

The window rule: a box shows whether the other person is there only while
you are at yours.

A clip is raw sound, 16 kHz, 16-bit, mono, at most MAX_SECONDS long. Both
ends use that one format, so nothing in the message has to be parsed.

Needs MQTT_PASSWORD in the environment (the class broker's password).
The class broker is shared: anyone on it can hear these clips.
"""
import argparse
import array
import atexit
import math
import os
import queue
import signal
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
MAX_HELD = 5                         # clips kept for someone who is away
TAP_SECONDS = 0.4                    # a press shorter than this is a tap, not a clip
DOUBLE_TAP_SECONDS = 0.6             # two taps this close together: here or away
LIGHT_RECORDING = 255                # button light while recording, out of 255
LIGHT_THERE = 20                     # dim glow: the other person is there
RING_PIXELS = 16                     # NeoPixel Ring 16 RGBW
NEODRIVER_ADDRESS = 0x60
NEODRIVER_PIN = 15                   # the NeoDriver's pixel output on its seesaw chip
RING_THERE = 40                      # warm white level when the other person is there, out of 255
JUST_LEFT_SECONDS = 10               # after they leave, the ring's lights go out one by one over this long (short for the show)
RING_ON_SECONDS = 1.6                # coming on, the ring's lights fill one by one round the circle over this long
NEAR_CM = 200                        # in the chair, pushed back, or beside the desk counts; the far wall read 280 cm
ARRIVE_SECONDS = 1.0                 # seen this long: here
LEAVE_SECONDS = 5.0                  # nothing seen this long: away (light off); 10 s felt slow in test 1
PLAY_SECONDS = 2.0                   # a clip plays only if someone was seen this recently, else it waits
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


def trim_silence(data):
    """Cut the quiet before the first word and after the last one.

    Loud means a tenth of the clip's own peak, so a quiet mic still works. A
    short margin stays on both ends so words are not clipped.
    """
    samples = array.array("h", data)
    peak = max((abs(s) for s in samples), default=0)
    if peak < 200:  # nothing but room noise: leave it alone
        return data
    loud = [i for i, s in enumerate(samples) if abs(s) >= peak // 10]
    start = max(0, loud[0] - RATE // 10)
    end = min(len(samples), loud[-1] + RATE // 5)
    return samples[start:end].tobytes()


class Box:
    """The rule, with no audio or network in it: play now, or hold.

    A box decides from its own presence only. What the broker says about the
    other box changes what we show, never whether we play.
    """

    def __init__(self, play, announce, say=print):
        self.play = play            # play(clip)
        self.announce = announce    # announce(here) to the other box
        self.say = say
        self.here = False
        self.other_here = {}
        self.left_at = {}           # who -> when they went from there to away
        self.held = []
        self.lock = threading.Lock()
        # Whether a clip may play right now. Plain presence by default; the
        # sensor narrows it to "someone seen in the last PLAY_SECONDS", so a
        # clip sent just after someone walks off waits instead of playing to
        # an empty room (test 1, Dec 5).
        self.can_play = lambda: self.here

    def set_here(self, here):
        with self.lock:
            if here == self.here:
                return
            self.here = here
            waiting, self.held = (self.held, []) if here else ([], self.held)
            others = dict(self.other_here)
        self.announce(here)
        if not here:
            self.say("you left")
            return
        self.say("you are here")
        for who, there in others.items():
            self.say(f"{who} is {'there' if there else 'away'}")
        for clip in waiting:
            self.say(f"playing a held clip, {len(clip) / BYTES_PER_SECOND:.1f} s")
            self.play(clip)

    def on_clip(self, who, clip):
        with self.lock:
            live = self.can_play()
            if not live:
                self.held.append(clip)
                del self.held[:-MAX_HELD]
                count = len(self.held)
        if live:
            self.say(f"clip from {who}: {len(clip) / BYTES_PER_SECOND:.1f} s, playing")
            self.play(clip)
        else:
            self.say(f"clip from {who} held, {count} waiting")

    def play_held_if_back(self):
        """Play held clips once someone is seen again.

        set_here only plays them on the away-to-here change. A clip held in
        the seconds before the box marks someone away would otherwise wait
        until they left and came back a second time.
        """
        with self.lock:
            if not self.held or not self.here or not self.can_play():
                return
            waiting, self.held = self.held, []
        for clip in waiting:
            self.say(f"playing a held clip, {len(clip) / BYTES_PER_SECOND:.1f} s")
            self.play(clip)

    def on_here(self, who, there):
        with self.lock:
            changed = self.other_here.get(who) != there
            # Only a real leave starts the fade. The away a box hears when it
            # first connects (retained, or the last will) is plain away.
            if self.other_here.get(who) and not there:
                self.left_at[who] = time.monotonic()
            elif there:
                self.left_at.pop(who, None)
            self.other_here[who] = there
            show = self.here and changed
        if show:
            self.say(f"{who} is {'there' if there else 'away'}")

    def other_is_there(self):
        with self.lock:
            return any(self.other_here.values())

    def other_state(self):
        """("there", 0), ("left", seconds since they left) or ("away", 0)."""
        with self.lock:
            if any(self.other_here.values()):
                return "there", 0
            since = min((time.monotonic() - t for t in self.left_at.values()), default=None)
        if since is not None and since < JUST_LEFT_SECONDS:
            return "left", since
        return "away", 0

    def waiting(self):
        with self.lock:
            return len(self.held)

    def who_is_away(self):
        with self.lock:
            return [who for who, there in self.other_here.items() if not there]


def player(clips, device):
    """One thread plays clips in order, off the MQTT network thread."""
    while True:
        subprocess.run(["aplay", *FORMAT, "-D", device, "-"], input=clips.get())


def pi_buttons():
    import board
    import digitalio
    buttons = []
    for pin in (board.D23, board.D24):  # top: talk, bottom: here or away
        button = digitalio.DigitalInOut(pin)
        button.switch_to_input(pull=digitalio.Pull.UP)
        buttons.append(button)
    talk, here = buttons
    return (lambda: not talk.value), (lambda: not here.value)  # pulled up: pressed reads LOW


def qwiic_talk_button():
    """The SparkFun Qwiic button as the talk button. Returns (pressed, light)."""
    import qwiic_button
    button = qwiic_button.QwiicButton()
    if not button.begin():
        sys.exit("Qwiic button not found. Check its cable.")
    button.LED_off()
    last = False

    def pressed():
        # A loose cable makes one read fail. Keep the last answer so a glitch
        # neither cuts a clip short nor stops the box.
        nonlocal last
        try:
            last = bool(button.is_button_pressed())
        except OSError:
            pass
        return last

    def light(level):  # 0 is off, 255 is full
        try:
            button.LED_on(level) if level else button.LED_off()
        except OSError:
            pass

    return pressed, light


class Ring:
    """The NeoPixel ring on the Adafruit NeoDriver, over I2C.

    Only the white LED in each pixel is used: warm white is the glow from
    the design calls. The pixels take their power from the 5 V terminal
    block on the NeoDriver.
    """

    def __init__(self):
        import board
        from adafruit_seesaw import neopixel, seesaw
        driver = seesaw.Seesaw(board.I2C(), addr=NEODRIVER_ADDRESS)
        self.pixels = neopixel.NeoPixel(driver, NEODRIVER_PIN, RING_PIXELS,
                                        pixel_order=neopixel.GRBW, auto_write=False)
        self.glow(0)

    def glow(self, level):  # 0 is dark, 255 is full
        self.arc(level, RING_PIXELS)

    def arc(self, level, count):
        """Light the first count pixels at level, the rest off."""
        try:
            for i in range(RING_PIXELS):
                self.pixels[i] = (0, 0, 0, level if i < count else 0)
            self.pixels.show()
        except OSError:
            pass  # a loose cable must not stop the box


def ring_next(target, shown, since_step):
    """How many lights to show now, given how many should be lit (target),
    how many are (shown) and the seconds since the last change.

    Going down follows the target at once: the countdown after they leave
    already moves one light at a time. Coming on never jumps: one more
    light per step, so the ring fills round the circle.
    """
    if target <= shown:
        return target
    if since_step < RING_ON_SECONDS / RING_PIXELS:
        return shown
    return shown + 1


def dark_on_exit(ring):
    """Turn the ring off when the program stops.

    The LEDs hold their last colour, so a stopped box would keep glowing as
    if the other person were there. atexit covers Ctrl-C. A closed ssh
    session (SIGHUP) or kill (SIGTERM) would end Python without running
    it, so those become a normal exit first.
    """
    atexit.register(ring.glow, 0)
    for stop in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(stop, lambda *_: sys.exit(0))


def distance_sensor():
    """The VL53L1X. Returns read(): centimetres, inf for nothing in range,
    or None when there is no new reading yet."""
    import adafruit_vl53l1x
    import board
    sensor = adafruit_vl53l1x.VL53L1X(board.I2C())
    sensor.distance_mode = 2     # long: short mode stops near 1.3 m, under NEAR_CM
    sensor.timing_budget = 100   # ms per reading
    sensor.start_ranging()

    def read():
        try:
            if not sensor.data_ready:
                return None
            distance = sensor.distance
            sensor.clear_interrupt()
        except OSError:
            return None
        return float("inf") if distance is None else distance

    return read


class Presence:
    """Here or away from the distance sensor, with no hardware in it.

    Here after something has been nearer than near_cm for ARRIVE_SECONDS.
    Away only after LEAVE_SECONDS with nothing near, so leaning back or a
    missed reading does not count as leaving.
    """

    def __init__(self, read, near_cm=NEAR_CM):
        self.read = read
        self.near_cm = near_cm
        self.here = False
        self.near_since = None
        self.last_near = None

    def update(self, now):
        distance = self.read()
        if distance is not None:
            if distance < self.near_cm:
                self.last_near = now
                if self.near_since is None:
                    self.near_since = now
            else:
                self.near_since = None
        if not self.here and self.near_since is not None and now - self.near_since >= ARRIVE_SECONDS:
            self.here = True
        elif self.here and now - self.last_near >= LEAVE_SECONDS:
            self.here = False
        return self.here

    def seen_recently(self, now):
        return self.last_near is not None and now - self.last_near < PLAY_SECONDS


class Screen:
    """Two lines of text on the PiTFT (box A) or the small OLED (box B).

    Set up the way the Lab 2 and Lab 4 examples do it.
    """

    def __init__(self, kind):
        import board
        from PIL import Image, ImageDraw, ImageFont
        self.Image, self.ImageDraw = Image, ImageDraw
        if kind == "pitft":
            import digitalio
            import adafruit_rgb_display.st7789 as st7789
            display = st7789.ST7789(board.SPI(), cs=digitalio.DigitalInOut(board.D5),
                                    dc=digitalio.DigitalInOut(board.D25), rst=None,
                                    baudrate=64000000, width=135, height=240,
                                    x_offset=53, y_offset=40)
            backlight = digitalio.DigitalInOut(board.D22)
            backlight.switch_to_output(value=True)
            self.backlight = backlight  # keep it, or the pin is released and the screen goes dark
            self.size, self.mode, points = (240, 135), "RGB", 40
            self.push = lambda image: display.image(image, 90)
        else:
            import adafruit_ssd1306
            display = adafruit_ssd1306.SSD1306_I2C(128, 32, board.I2C())

            def push(image):
                display.image(image)
                display.show()

            self.size, self.mode, points = (128, 32), "1", 14
            self.push = push
        self.font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", points)
        self.step = self.size[1] // 2

    def show(self, lines):
        image = self.Image.new(self.mode, self.size)
        draw = self.ImageDraw.Draw(image)
        for row, text in enumerate(lines):
            draw.text((2, row * self.step), text, font=self.font, fill="white")
        try:
            self.push(image)
        except OSError:
            pass  # a loose display cable must not stop the box


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--name", required=True, help="this box: a or b")
    parser.add_argument("--button", choices=["pi", "qwiic", "key"], default="pi",
                        help="pi: two buttons on GPIO 23 and 24. qwiic: Qwiic button talks, "
                             "GPIO 24 is here or away. key: keyboard")
    parser.add_argument("--screen", choices=["none", "pitft", "oled"], default="none",
                        help="show here or away on the PiTFT or the Qwiic OLED")
    parser.add_argument("--ring", action="store_true",
                        help="NeoPixel ring on the NeoDriver: comes on light by light, glows while "
                             "they are there, goes out light by light after they leave")
    parser.add_argument("--sensor", action="store_true",
                        help="the distance sensor decides here or away (taps and GPIO 24 stop doing it)")
    parser.add_argument("--near-cm", type=float, default=NEAR_CM,
                        help=f"nearer than this counts as at the box (default {NEAR_CM})")
    parser.add_argument("--greeting", action="store_true",
                        help="the first thing you record becomes your away message")
    parser.add_argument("--mic", default="default", help="ALSA capture device (arecord -L)")
    parser.add_argument("--speaker", default="default", help="ALSA playback device (aplay -L)")
    parser.add_argument("--broker", default=os.getenv("MQTT_BROKER", "farlab.infosci.cornell.edu"))
    parser.add_argument("--port", type=int, default=1883)
    parser.add_argument("--username", default=os.getenv("MQTT_USERNAME", "idd"))
    args = parser.parse_args()

    if (args.ring or args.sensor) and args.button == "key":
        parser.error("--ring and --sensor need a Pi (--button pi or qwiic)")

    password = os.getenv("MQTT_PASSWORD")
    if not password:
        sys.exit("Set MQTT_PASSWORD first (the class broker's password).")

    clip_topic = f"{ROOT}/{args.name}/clip"
    here_topic = f"{ROOT}/{args.name}/here"
    greeting_topic = f"{ROOT}/{args.name}/greeting"
    greetings = {}  # who -> their away message; kept by the broker, so it survives a restart
    recording_greeting = args.greeting

    clips = queue.Queue()
    threading.Thread(target=player, args=(clips, args.speaker), daemon=True).start()

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"akvar-{args.name}")
    client.username_pw_set(args.username, password)
    client.reconnect_delay_set(min_delay=1, max_delay=10)
    # If this box dies, the broker tells the other one we are away.
    client.will_set(here_topic, "0", qos=1, retain=True)

    box = Box(play=clips.put,
              announce=lambda here: client.publish(here_topic, "1" if here else "0", qos=1, retain=True))

    def on_connect(client, userdata, flags, reason_code, properties):
        print(f"MQTT: {reason_code}", flush=True)
        client.subscribe([(f"{ROOT}/+/clip", 1), (f"{ROOT}/+/here", 1), (f"{ROOT}/+/greeting", 1)])
        client.publish(here_topic, "1" if box.here else "0", qos=1, retain=True)

    def on_message(client, userdata, message):
        _, _, who, kind = (message.topic.split("/") + ["", ""])[:4]
        who = repr(who[:16])
        if message.topic in (clip_topic, here_topic, greeting_topic):
            return  # our own messages echoed back by the broker
        data = message.payload
        sound = MIN_BYTES <= len(data) <= MAX_BYTES and len(data) % 2 == 0
        if kind == "here":
            if data in (b"0", b"1"):
                box.on_here(who, data == b"1")
        elif kind == "clip":
            if sound:
                box.on_clip(who, data)
            else:
                print(f"dropped a {len(data)} byte message from {who}", flush=True)
        elif kind == "greeting" and sound:
            greetings[who] = data  # only ever played here, to the person who just sent

    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(args.broker, args.port, keepalive=30)
    client.loop_start()

    recorder = Recorder(args.mic)

    def start_talking():
        box.set_here(True)  # talking counts as being here
        recorder.start()

    def send():
        nonlocal recording_greeting
        data = trim_silence(recorder.stop())
        seconds = len(data) / BYTES_PER_SECOND
        if len(data) < MIN_BYTES:
            print("too short, not sent", flush=True)
            return
        if recording_greeting:
            recording_greeting = False
            client.publish(greeting_topic, data, qos=1, retain=True)
            print(f"away message saved: {seconds:.1f} s", flush=True)
            return
        client.publish(clip_topic, data, qos=1)
        if box.other_is_there():
            print(f"clip sent: {seconds:.1f} s, live", flush=True)
            return
        print(f"clip sent: {seconds:.1f} s, they are away, it waits for them", flush=True)
        for who in box.who_is_away():
            if who in greetings:
                print(f"playing the away message from {who}", flush=True)
                clips.put(greetings[who])

    if args.button in ("pi", "qwiic"):
        talk_down, here_down = pi_buttons()
        light = lambda level: None
        if args.button == "qwiic":
            talk_down, light = qwiic_talk_button()
            print("Qwiic button: hold and talk. GPIO 24: here or away.", flush=True)
        else:
            print("Top button: hold and talk. Bottom button: here or away.", flush=True)
        presence = Presence(distance_sensor(), args.near_cm) if args.sensor else None
        if presence:
            box.can_play = lambda: box.here and presence.seen_recently(time.monotonic())
        if presence:
            print(f"Distance sensor: here when nearer than {args.near_cm:.0f} cm.", flush=True)
        else:
            print("Double tap the talk button: here or away.", flush=True)
        ring = Ring() if args.ring else None
        if ring:
            dark_on_exit(ring)
        ring_shown = None  # lights lit at the last write; None forces the first write
        ring_stepped = 0.0  # when the ring last changed

        def mark_here(here):
            # With the sensor on, it alone decides; two sources would fight.
            if presence is None:
                box.set_here(here)

        if recording_greeting:
            print("Hold the talk button and say your away message.", flush=True)
        was_talking = was_here_down = was_recording = False
        pressed_at = last_tap = 0.0
        shown = None  # light level last written; None forces the first write
        screen = Screen(args.screen) if args.screen != "none" else None
        drawn = None  # what the screen last showed
        while True:
            talking, here_pressed = talk_down(), here_down()
            now = time.monotonic()
            if talking and not was_talking:
                pressed_at = now
                recorder.start()  # the mic starts now so the first word is not lost
            elif was_talking and not talking:
                if now - pressed_at >= TAP_SECONDS:
                    mark_here(True)  # talking counts as being here
                    send()
                else:  # a tap: nothing is sent, two in a row switch here and away
                    recorder.stop()
                    if now - last_tap <= DOUBLE_TAP_SECONDS:
                        mark_here(not box.here)
                        last_tap = 0.0
                    else:
                        last_tap = now
            if here_pressed and not was_here_down:
                mark_here(not box.here)
            if presence:
                box.set_here(presence.update(now))  # no-op unless it changed
                box.play_held_if_back()
            # A press only counts as recording once it has outlasted a tap, so a
            # tap neither marks us here nor shows as recording.
            recording = talking and now - pressed_at >= TAP_SECONDS
            if recording and not was_recording:
                mark_here(True)
                print("recording...", flush=True)
            was_recording = recording
            # The light: bright while recording; a dim glow when the other person
            # is there, shown only while we are here too (the window rule).
            if recording:
                level = LIGHT_RECORDING
            elif box.here and box.other_is_there():
                level = LIGHT_THERE
            else:
                level = 0
            if level != shown:
                light(level)
                shown = level
            state, since = box.other_state()
            if ring:
                # Window rule again: dark while we are away, whatever they do.
                if not box.here or state == "away":
                    lit = 0
                elif state == "there":
                    lit = RING_PIXELS
                else:  # just left: the lights go out one by one around the circle
                    left = max(0.0, 1 - since / JUST_LEFT_SECONDS)
                    lit = math.ceil(RING_PIXELS * left)
                lit = ring_next(lit, ring_shown or 0, now - ring_stepped)
                if lit != ring_shown:
                    ring.arc(RING_THERE, lit)
                    ring_shown = lit
                    ring_stepped = now
            if screen:
                # Same window rule: the other person's line shows only while we are here.
                if recording:
                    lines = ("Recording", "")
                elif box.here:
                    them = {"there": "Them: there", "left": "Them: just left", "away": "Them: away"}
                    lines = ("You: here", them[state])
                else:
                    waiting = box.waiting()
                    lines = ("You: away", f"{waiting} waiting" if waiting else "")
                if lines != drawn:
                    screen.show(lines)
                    drawn = lines
            was_talking, was_here_down = talking, here_pressed
            time.sleep(0.02)
    else:
        while True:
            if input("Enter = talk, h = here or away  ").strip().lower() == "h":
                box.set_here(not box.here)
                continue
            start_talking()
            input("recording... Enter = send  ")
            send()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
