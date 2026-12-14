# Final Project

CS 5424, Fall 2026.

**[Watch the test at the show](#test-2-dec-7-the-show-finished-boxes)** (88 seconds, Dec 7)

<img src="media/both-boxes.jpg" alt="Both boxes from the front, B with the blue button and A with the red one" width="640">

Jump to: [what I built](#what-i-built), [how the design changed](#how-the-design-changed), [user tests](#user-tests), [how to rebuild it](#how-to-rebuild-it), [reflection](#reflection), [AI use](#ai-use). The plan from November comes first, as I wrote it then.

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

## Functional check-off (Dec 1)

This section is as I wrote it for the check-off. The finished boxes are further down.

The one thing that has to work is the link between the two boxes: I hold the button on one box, talk, let go, and my voice plays on the other box. Everything else in Akvar sits on that. Presence is the same kind of message with a yes or no in it, and a held voice message is the same clip played later.

It works between two Raspberry Pis as of Dec 1, in both directions.

https://github.com/user-attachments/assets/3929424a-1f1f-4074-afae-8877c003c6c3

The video above has subtitles. The original file, full size and without them: [media/checkoff-two-pis.mp4](media/checkoff-two-pis.mp4)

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

Not built at that point: the distance sensor in place of the double tap, the light ring and week lights, quiet hours, and the box bodies.

To run it, one line per box. `run.sh` picks the venv, reads the class broker password from my Lab 6 station file, and on the Pi stops the course's screen service, which otherwise holds the PiTFT. The service comes back on reboot. The Pis need `sparkfun-qwiic-button` and `adafruit-circuitpython-ssd1306` in the labs' venv at `~/venv`.

```
./run.sh --name a --button qwiic --screen pitft    # box A, Pi with the PiTFT
./run.sh --name b --button qwiic --screen oled     # box B, Pi with the Qwiic OLED
./run.sh --name b --button key                     # a laptop instead of a Pi: python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
./run.sh --name a --button key --greeting          # record box A's away message: the first thing I say is saved
```

## What I built

Two cardboard boxes that run the same code. Box A has a red button, box B a blue one.

<img src="media/ring-full.jpg" alt="Box B with the ring full" width="300"> <img src="media/ring-part.jpg" alt="Box B with the ring partly out" width="300">

Left: the other person is there. Right: they just left and the lights are going out. I set the ring by hand for these photos; the [video](#test-2-dec-7-the-show-finished-boxes) has it working.

<img src="media/on-desk.jpg" alt="Box B on my desk" width="300">

Box B on my desk.

<img src="media/top-button.jpg" alt="A finger on the talk button on top of box B" width="300"> <img src="media/side-speaker.jpg" alt="The speaker slots on the side" width="300">

When I walk up, the distance sensor sees me within a second and my box tells the other one I'm here. If the other person is at their box, my ring comes on one light at a time around the circle and stays full. I only see that while I'm at mine.

I hold the button, talk and let go, and the clip plays on their box. If they walk away, after five seconds my ring's lights go out one by one over ten seconds, and then it's dark. If I send something while they're away, their box holds it, up to five clips, and mine plays their away message so I know it's waiting. When they come back, their box plays what it held.

## How the design changed

The idea as I first submitted it is the [concept from Nov 10](https://github.com/umasshia/Interactive-Lab-Hub/blob/46d7712d7c6d7f8244fa69e943e3c7f0a0b26f09/Final%20Project/README.md). The [plan from Nov 11](https://github.com/umasshia/Interactive-Lab-Hub/blob/414bb4181d08a957a68ac9c8d8e0b207b0c33fee/Final%20Project/README.md) is the one at the top of this page.

<img src="media/first-sketch.jpg" alt="Four views of the first box design: front, side cutaway, back and three quarter" width="560">

The first design for the box, from Nov 30: the talk button in the middle of the ring, the week lights in a row under it, and the speaker on the floor. It is from my concept, and the drawing was made with an image generator from my directions. The real box came out taller, with the button on top and the speakers on the sides.

I originally wanted it to be smaller and square, but I quickly realized most speakers wouldn't fit. Then when the speakers I ordered arrived (the listing didn't give measurements), I found out I'd need to make the box even bigger.

The plan had a lot more in it than the boxes do. I cut the week lights and quiet hours for time, and dropped the day/night mode once it got too complicated. I have not tested it with my sister yet. I also didn't set up my own broker, so it still runs on the class one.

I wanted the body to be a white 3D print with the face thin enough for the light to come through. The printers were held up and the lab didn't have enough plywood, so it's laser-cut cardboard, white side out.

The button started as the PiTFT's buttons, then a Qwiic button, which turned out too small. Now it's a 12 mm push button on top, because pressing a button that faces you is awkward. The first hole was 12 mm and the cap got stuck in it, so I recut it at 14.5 mm.

Being there was a double tap at first and is a distance sensor now. I decided "there" means at my desk, pushed back in the chair or beside it, so 2 m. 1.5 m cut off the chair pushed back. In class rooms 2 m picked up furniture, so at the show box A was at 120 cm and box B at 65.

Both boxes had a screen that said here or away. I took them off and the ring does that job. The ring was going to fade over two minutes. For the show it goes out light by light over ten seconds, and the day of the show I made it come on in a circle too.

### Building it

On Dec 1 box B's first button was jumper wires I touched together.

<img src="media/build/1-jumper-wires.jpg" alt="Jumper wires on the Pi header" height="220">

On Dec 4 I soldered both rings at the Makerlab and lit the first one through the driver. The wires came off on the way home, so test 1 had no rings.

<img src="media/build/2-soldering.jpg" alt="Soldering the ring" height="220"> <img src="media/build/3-ring-wired.jpg" alt="The ring with its wires on" height="220"> <img src="media/build/4-first-chain.jpg" alt="Pi, button, sensor and light driver connected" height="220">

Dec 6 was the new button, the rings re-soldered, and the box. The laser only burned lines at first because it was out of focus.

<img src="media/build/6-button.jpg" alt="The push button soldered to two wires" height="220"> <img src="media/build/5-pi-wiring.jpg" alt="Wires on the Pi header" height="220"> <img src="media/build/7-burned.jpg" alt="Burned outlines that did not cut through" height="220">

<img src="media/build/8-laser.jpg" alt="The laser cutter" height="220"> <img src="media/build/9-cut-sheet.jpg" alt="The cut sheet" height="220">

<img src="media/build/10-face-and-speaker.jpg" alt="The face with the ring and sensor taped on, and a speaker on a side wall" height="220"> <img src="media/build/11-inside.jpg" alt="Box A glued, before the back goes on" height="220">

## User tests

### Test 1, Dec 5: housemates, bare boards

The plan was two people in two rooms, one box each, talking to each other while I watch and film. I wanted to see if they understood the light and what happens when one of them walks away. There were three housemates in all. The boxes were bare boards with no rings and no screens, so the only sign of the other person was the glow on the button.

They said hi and answered each other live. Then one walked off and the other sent "Hey, are you there?". The away message played, and when the first one came back the held message played.

What I saw:

- They didn't really get what the light was.
- The light went out almost too slow.
- Someone sent a message right after the other one left, and instead of being held it played to the empty room.
- The away message was in my voice, and it didn't make sense to them.

What I changed after it:

| Problem | Change | Code |
|---|---|---|
| A message played to an empty room | A clip plays only if the sensor saw someone in the last 2 seconds. Otherwise it waits | [`2dfe776`](https://github.com/umasshia/Interactive-Lab-Hub/commit/2dfe776e8a239c4dddc987632ac7ba6a64f89991) |
| The light was slow to go out | Away after 5 seconds, was 10 | [`2dfe776`](https://github.com/umasshia/Interactive-Lab-Hub/commit/2dfe776e8a239c4dddc987632ac7ba6a64f89991) |
| The light wasn't clear | A ring that goes out light by light when they leave, and fills in a circle when they arrive | [`4b16780`](https://github.com/umasshia/Interactive-Lab-Hub/commit/4b167803a1fbe8e69ecbeb1006b64196b8b769cb), [`c9789df`](https://github.com/umasshia/Interactive-Lab-Hub/commit/c9789df82e3928f9e6faaa35a45fee516dd94704) |
| The away message | Left it. I wasn't sure a new recording would be better | |

### Test 2, Dec 7: the show, finished boxes

The plan was the same thing with those changes in, with people from the class. The show was like a poster session, everyone showing their devices at once. About 7 people tried it. The boxes were across the room from each other, and I filmed one live test with a classmate, who was fine with being in the video.

The video, 88 seconds, with subtitles. The original file, full size and without them: [media/show-test.mp4](media/show-test.mp4)

https://github.com/user-attachments/assets/a77ff649-c3f0-4240-a143-6b84645d74b7

| Time | What to look for |
|---|---|
| 0:02 | I walk up to box A and its ring fills around the circle |
| 0:05 to 1:00 | We talk back and forth between the boxes |
| 0:40 | I hold the button and talk |
| 1:01 | I leave box A and walk over to box B |
| 1:07 | Box B's ring goes out one light at a time, because I left |
| 1:22 | I'm back at box A and box B's ring is on again |

What I saw over the evening:

- It was kind of intuitive, but I needed to explain it to most people.
- Some people didn't hold the button. They pressed it and talked.
- The room was loud, especially on box B's side, so what box B recorded was hard to hear.
- When both buttons were held at the same time, some crazy sounds went through, really jarring and loud.

In the video the classmate can tell that I left and came back from the ring going out and coming on again. The four things above are not fixed. A press shorter than 0.4 seconds sends nothing and the box gives no sign of it, so the people who pressed and talked lost their message. I haven't found out what makes the sound when both buttons are held.

## How to rebuild it

### Parts, for each box

| Part | What it does |
|---|---|
| Raspberry Pi 5, 8 GB, 27 W supply, microSD card with the course image | runs `node.py` |
| VL53L1X distance sensor (Adafruit 3967) | decides if someone is there |
| NeoPixel Ring, 16 RGBW, warm white (Adafruit 2854) | shows the other person |
| NeoDriver (Adafruit 5766) | drives the ring over I2C |
| USB-A plug with screw terminals (Adafruit 3628) | 5 V for the ring from a Pi USB port |
| Waveshare USB sound stick with two 8 ohm speakers | mic and speakers |
| 12 mm push button with a round cap | hold to talk |
| Qwiic cable with female sockets, one Qwiic cable | wiring |
| 3 mm corrugated cardboard, white on one side, about 46 x 32 cm | the body |

### Wiring

| From | To |
|---|---|
| Pi pin 1 (3.3 V) | Qwiic red |
| Pi pin 3 (SDA) | Qwiic blue |
| Pi pin 5 (SCL) | Qwiic yellow |
| Pi pin 9 (ground) | Qwiic black |
| Qwiic cable | distance sensor, then a second cable to the NeoDriver |
| Pi pins 14 (ground) and 16 (GPIO 23) | the two sides of the button |
| USB plug + and − | NeoDriver 5V in and GND in |
| NeoDriver GND out, data, 5V out | ring Ground, Data Input, Power 5V DC |
| USB sound stick | any Pi USB port |

`i2cdetect -y 1` should show `29` (sensor) and `60` (NeoDriver). Tin the ring's wires and glue them down. My first ones came off.

### Body

[`laser/make_box.py`](laser/make_box.py) makes the cut file. It has the sizes at the top if a part or the cardboard is different. Cut [`akvar-box-cut.svg`](laser/akvar-box-cut.svg) once per box, white side up. At the Makerlab that was the Trotec with the preset "Maker LAB Cardboard 3mm", after focusing at the machine. [`akvar-face-top-cut.svg`](laser/akvar-face-top-cut.svg) is only the face and the top, for a recut.

![The panels with their names](laser/akvar-box-labelled.svg)

1. Glue the face, sides, top and bottom together, white side out.
2. Glue the ring behind the round window with paper between them.
3. Put the sensor behind the small hole and tape it down well. If it moves, it reads the inside of the box.
4. Put the button through the top and a speaker behind the slots on each side.
5. Put the Pi on the back panel, run the power cable out the notch, and tape the back on like a door.

Box B with the back open. The Pi is on the back panel, with the USB plug that powers the ring. The speakers are on the side walls, and the ring and the sensor are behind the face.

<img src="media/back-open.jpg" alt="Box B with the back open, Pi on the back panel" width="420">

The inside of the face: the ring's mount is taped over the window, with the sensor under it. On the right, the back closed.

<img src="media/inside-face.jpg" alt="Inside the face, ring mount and sensor taped in place" width="300"> <img src="media/back-closed.jpg" alt="The closed back, with the cable notch and air slots" width="300">

### Software

```
git clone -b Fall2026 https://github.com/umasshia/Interactive-Lab-Hub.git
cd Interactive-Lab-Hub
source ~/venv/bin/activate      # the labs' venv
pip install paho-mqtt adafruit-blinka adafruit-circuitpython-vl53l1x adafruit-circuitpython-seesaw
cd "Final Project/akvar"
python parts_test.py ring       # the ring lights up
python parts_test.py sensor     # prints the distance, Ctrl-C stops
```

Run the sensor test with nobody in front. `--near-cm` has to be lower than what it reads. Then one line per box:

```
./run.sh --name a --button pi --sensor --ring --near-cm 120     # box A
./run.sh --name b --button pi --sensor --ring --near-cm 120     # box B
```

Add `--greeting` once to record an away message: the first thing you say is saved. Both boxes need to reach the class broker. If one can't find it by name, add `--broker` with its address.

### Files

- [`akvar/node.py`](akvar/node.py): the whole program, same on both boxes
- [`akvar/run.sh`](akvar/run.sh): starts it
- [`akvar/parts_test.py`](akvar/parts_test.py): checks the ring and the sensor
- [`laser/`](laser/): the box

## Reflection

The biggest challenge was sourcing the right parts for everything. Each time I acquired a component, I would discover it was incompatible for one reason or another, either with the other Pi attachments or with the box itself. The mic, driver, and speakers in particular did not fit together properly.

If I were to do this again, I would start earlier, although other class finals and projects did take up a significant amount of my time. I would map everything out in detail beforehand, confirm the dimensions of every part, and put together an accurate diagram before purchasing anything. I would also practice soldering ahead of time, since it took me a few failed attempts before I got the hang of it.

I had planned to include several additional features, such as the week lights and a 3D-printed enclosure. I did not account for how backed up the lab would become toward the end of the semester, which made those additions unrealistic.

I assumed it would be obvious to users that the button needed to be held down while speaking. It was not. People would tap it and only very short bursts of messages would come out. Some users also pressed the button harder than expected, which caused the tape to come loose on one of the units.

The skills I developed through this project were soldering, laser printing, and wiring.

## AI use

The idea and the design are mine: the both-there rule, the double tap, the away message, what counts as there, the button on top, taking the screens off, and the ring going out and filling in a circle. I built the boxes, soldered, ran the tests, and what I saw in them is in my words. The reflection is my own writing.

Claude helped me research what exists and find the parts. It wrote the code in `akvar/` and `laser/make_box.py` from my decisions, helped me lay out the parts inside the box, got the times out of the test videos, and helped me write this README from my notes. The subtitles are a Whisper transcript that I corrected, and Claude burned them in. The drawing of the first design was made with an image generator from my directions.
