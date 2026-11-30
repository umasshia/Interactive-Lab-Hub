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

It works as of Nov 30, in both directions. Box A is my Pi with the PiTFT, a mic and a speaker. I only have one Pi, so box B is my laptop for now. Holding the top PiTFT button records, letting go sends the clip to the class MQTT broker on `IDD/akvar/a/clip`, and the laptop plays it. On the laptop Enter starts and stops the recording, and the Pi's speaker plays it.

On the Pi:

```
recording...
clip sent: 1.8 s
```

On the laptop:

```
clip from 'a': 1.8 s, playing
```

Both boxes run the same script, [`akvar/node.py`](akvar/node.py). Recording is `arecord` and playing is `aplay`, so there is no audio library to install. A clip is raw sound in one fixed format (16 kHz, 16-bit, mono) and at most ten seconds, and a box drops anything that is not that. The class broker is shared, so anyone on it could listen in. For the test with my sister I will use my own broker.

Not built yet: presence, the rule that a clip only plays live when both people are there, held messages, quiet hours and the lights.

To run it on the Pi, with the venv from the labs. The course's screen service holds the PiTFT buttons, so it has to be stopped first. It comes back on reboot.

```
sudo systemctl stop piscreen.service
. ~/venv/bin/activate
cd "Final Project/akvar"
pip install -r requirements.txt
export MQTT_PASSWORD=...        # the class broker password
python node.py --name a
```

On a laptop:

```
cd "Final Project/akvar"
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
export MQTT_PASSWORD=...
python node.py --name b --button key
```

## AI use

The idea is mine. Claude helped look up what exists and write this up. Claude wrote `akvar/node.py` from my plan and drafted the check-off section from what I ran; I ran the tests myself.
