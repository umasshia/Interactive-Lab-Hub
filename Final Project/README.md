# Final Project

Concept, CS 5424 Fall 2026.

## Name

Akvar (means I'm here in Georgian)

## Team

Solo

## Big idea

Two small boxes that let two people say something to each other quickly, but only go live when both are there.

I can never catch my sister. She is in Armenia, nine hours ahead, and a call is too much for something real quick. I want what you get living with someone: you're both in the kitchen or at your desks and you just say something.

Each box notices when someone is near it and has a ring of light. The box only shows the other person while you're at yours, so it works like a window: if I can see her, she can see me, and nobody can check on the other from across the room. If she's there, the ring glows, I hold the button, talk, let go, and it plays on her box. She answers the same way. If she just left, the glow is fading and I know I just missed her. If she's not there, it waits as a voice message and plays when she walks up, but not in her night. Each day we catch each other, one of seven lights stays on, so the box shows our week.

Friendship lamps and the Good Night Lamp only send a signal one way. Alexa Drop In lets one person go live whether or not the other is there. This only goes live when both are, and it works the same in both directions.

## Timeline

Core loop: hold the button on box A, talk, let go, it plays on box B within about two seconds. Live talk and voice messages are the same clip, played now or later, so I build that first.

- Nov 11 to 15: two Pis on MQTT, button on A lights B, then a clip from A plays on B.
- Nov 16 and 18: push-to-talk both ways, presence sensors, glow only when both are at their boxes.
- Nov 19 to 25: hold clips when nobody's there, quiet hours (each box has its own time zone setting), fading glow, week lights, cardboard boxes, first test with two or three people.
- Week of Dec 1: check-off.
- Dec 1 to 5: test with classmates in two rooms and with my sister, then change things.
- Dec 7: show, boxes at opposite ends of the room.
- Dec 14: write-up and video.

## Parts needed

Two Pis (I have one), two USB mics and speakers (I have one set from Lab 3), two presence sensors (VL53L1X distance sensor or a PIR motion sensor), two NeoPixel rings, 14 small LEDs for the week lights, two Qwiic buttons. Python, MQTT, and the Lab 3 audio setup. My own broker for the test with my sister, since the class broker is shared.

## Fall-back plan

If audio between two boxes doesn't work by Dec 1, the far end becomes a phone web page. If presence sensing is unreliable, presence becomes a button. If the light ring is a problem, one LED at three brightness levels covers live, just missed and away, and the week lights get cut. For testing, a classmate can play clips by hand from a laptop.

## Functional check-off

The one thing that has to work is the link between the two boxes: I hold the button on one box, talk, let go, and my voice plays on the other box. Everything else in Akvar sits on that. Presence is the same kind of message with a yes or no in it, and a held voice message is the same clip played later.

It works between two Raspberry Pis as of Dec 1, in both directions.

https://github.com/user-attachments/assets/df6b3791-30fa-4462-90a2-72947a84e49d

The same video as a file, full size: [media/checkoff-two-pis.mp4](media/checkoff-two-pis.mp4)

Box A is my Pi 5 with the PiTFT, a USB mic and a USB speaker. Box B is a second Pi 5 with a USB mic, speakers on a USB audio adapter, and a small OLED. Each box has a Qwiic button. Holding it records, and the button lights up while it does. Letting go sends the clip to the class MQTT broker on `IDD/akvar/a/clip` or `IDD/akvar/b/clip`, and the other box plays it. On Nov 30 I first ran this between the Pi and my laptop. At the check-off on Dec 1 the laptop did not read as a device, so I bought a second Pi and set it up from a copy of the first one's card.

Both boxes run the same script, [`akvar/node.py`](akvar/node.py). Recording is `arecord` and playing is `aplay`, so there is no audio library to install. A clip is raw sound in one fixed format (16 kHz, 16-bit, mono) and at most ten seconds, and a box drops anything that is not that. The script cuts the silence before the first word and after the last one. The class broker is shared, so anyone on it could listen in. For the test with my sister I will use my own broker.

The both-there rule works too, with the button standing in for the presence sensor. A double tap says I'm here or I left. A clip plays at once only if the person at the receiving box is there. If they are away, the box holds it and plays it when they come back. Each box can also keep a short away message in its owner's voice. When I send to someone who is away, my box plays their away message, so I know my clip is waiting.

A box only shows whether the other person is there while I am at mine. For now the screens show it in two lines (`You: here`, `Them: away`, or how many clips are waiting), and the button glows dimly when the other person is there. The light ring will take over both jobs.

I ran all of it between the two Pis on Dec 1: a clip each way, a clip held and played on return, and the away message. Lines from the two terminals that night:

```
box A   clip sent: 1.8 s, live
box B   clip from 'a': 1.8 s, playing
box B   clip sent: 2.0 s, live
box A   clip from 'b': 2.0 s, playing
```

Each box decides from its own button whether to play or hold, so a fake presence message on the shared broker cannot make a box talk into an empty room. A fake away message could only play on the box of the person who just sent a clip.

Not built yet: the distance sensor in place of the double tap, the light ring and week lights, quiet hours, and the box bodies.

To run it, one line per box. `run.sh` picks the venv, reads the class broker password from my Lab 6 station file, and on the Pi stops the course's screen service, which otherwise holds the PiTFT. The service comes back on reboot. The Pis need `sparkfun-qwiic-button` and `adafruit-circuitpython-ssd1306` in the labs' venv at `~/venv`.

```
./run.sh --name a --button qwiic --screen pitft    # box A, Pi with the PiTFT
./run.sh --name b --button qwiic --screen oled     # box B, Pi with the Qwiic OLED
./run.sh --name b --button key                     # a laptop instead of a Pi: python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
./run.sh --name a --button key --greeting          # record box A's away message: the first thing I say is saved
```

## AI use

The idea is mine, and so are the double tap, the away message and putting here or away on the screens. Claude helped look up what exists, helped pick the parts, and suggested the dim glow on the button. Claude wrote `akvar/node.py` from my plan and drafted this check-off section from what I ran; I ran the tests myself.
