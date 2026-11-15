# Distributed Interaction: Shared Garden

**Team:** Giorgi (Samu) Samushia (gs799, umasshia) and Hao Chen (Alex) Xiong (Ne8ula) for Part C. Parts A and B are mine alone.

**Project name:** Shared Garden (Alex's design, [their Lab 6 write-up](https://github.com/Ne8ula/Interactive-Lab-Hub/tree/Fall2026/Lab%206))

**Team size:** two people and two Pis. The handout asks for three of each. I missed team formation, asked the TA, and Albert said a team of two was fine for Part C. A phone page stands in for the third station.

**AI use:** Claude drafted this README from my checklist, screenshots and terminal output, and helped me debug the Pi (the dead colour sensor, the I2C bus, the screen's chip select pin). The five ideas in Part A are mine; Claude only fixed typos. The user testing words are the testers', written down by Alex. The reflection is mine.

Two Pis and a phone look after one plant on a laptop screen. My Pi is the watering can.

---

## Part A: MQTT messaging

`mosquitto-clients` installed on the Pi. Subscribed to `IDD/#` in one terminal, published `Hello!` to `IDD/test/giorgi` from another, and it showed up in the subscriber and on the course viewer.

![IDD/test/giorgi Hello! on the course MQTT viewer](media/part-a-mqtt-viewer-hello.png)

The first thing the subscriber printed was a pile of other teams' retained game state: a hot potato game with seats, a shared pet named Longan, a cooking game, a `bathroom-pi` description from the stretch exercise. Retained messages are what the broker hands you the moment you subscribe, which made the "agree on nothing in advance" point obvious: every team had invented its own topic tree and its own idea of what `0` or `1` means.

### Five ideas for messaging between devices

**Family free-to-talk button.** I have a Pi on my desk that shows my dad and sister and lets me call them. Right now it guesses whether it's a good time from the time zone. Instead, my dad and my sister each get a button that sends free or busy to `IDD/samu/family/david/status` and `IDD/samu/family/sister/status`. The Pi listens and shows who is actually free. The problem is that if the buttons are made by different people, they might not agree on what the message means, like one using 1 for free and the other 1 for busy.

**Penalty shootout.** Two devices, one is the kicker and one is the keeper. The kicker picks left, middle or right with a joystick and sends it to `IDD/samu/penalty/kick`. The keeper picks a dive direction at the same time and sends it to `IDD/samu/penalty/dive`. A third device listens to both, decides goal or save, and plays a crowd cheer or a groan. First to 5 wins. It can be across the room or across the world, like me vs my friend in Georgia.

**Co-op Wordle.** One device is the host and picks a secret 5-letter word. Two players each have a device with a small screen and a way to type. We take turns guessing, and each guess goes to `IDD/samu/wordle/guess`. The host checks it and sends the colors back to `IDD/samu/wordle/board`, like GYXXG for green, yellow, gray. Both screens show the same board, so we're solving it together with 6 guesses total.

**Deployed apps light strip.** A monitoring box checks my deployed apps every minute and sends each one's status to `IDD/samu/apps/<app name>/status`: up, slow or down. An LED strip on my desk has one light per app, green for up, yellow for slow, red for down. It listens to `IDD/samu/apps/+/status`, so a new app gets picked up without changing the code. When I push a deploy, the light pulses blue until it's live and plays a sound when it finishes.

**Bathroom line light.** At bars the bathroom line is always a guess. A sensor by the bathroom counts how many people are waiting and sends the number to `IDD/samu/bar/bathroom/line` every few seconds. A light at the bar listens and shows green for nobody waiting, yellow for one or two, red for three or more. You look at the light and decide whether to go now or order another drink first.

---

## Part B: Collaborative pixel grid

**Server.** The course `app.py` on my laptop, in a venv from `requirements-server.txt`. It prints a stack of eventlet monkey-patch tracebacks at import because Flask is imported before eventlet; the server still comes up on port 5000 and its MQTT bridge works.

**Sensor.** My APDS-9960 is dead. Its green power LED comes on, but it never answers on I2C: nothing at `0x39` through the PiTFT's Qwiic port or through the servo pHAT, on either of its sockets, with two cables, alone on the bus. On the same bus the MPR121 answers at `0x5a` and the pHAT's PCA9685 at `0x40`, so the bus is fine and the sensor isn't. The course publisher confirms it:

```
MAC Address: 88:a2:9e:c8:50:b1
Initializing color sensor...
ValueError: No I2C device at address: 0x39
```

**Fallback.** The publisher sends a JSON message with the Pi's MAC and an RGB colour to `IDD/pixelgrid/colors`. I sent the same message from the Pi by hand instead of from the sensor:

```bash
mosquitto_pub -h farlab.infosci.cornell.edu -p 1883 -u idd -P '...' -t 'IDD/pixelgrid/colors' \
  -m '{"mac":"88:a2:9e:c8:50:b1","ip":"192.168.1.222","r":255,"g":80,"b":0,"timestamp":0}'
```

The server can't tell the difference, so my Pi still owns a pixel and the Pi to broker to server to browser chain is the real one. Only the colour source changed. The grid below has two pixels: a cyan test pixel published from the laptop and my Pi in orange.

![Pixel grid with two pixels, laptop test in cyan and my Pi in orange](media/part-b-grid-two-pixels.png)

<img src="media/part-b-pi-setup.jpeg" width="400" alt="Pi 5 with the Mini PiTFT showing its IP and MAC, the dead APDS-9960 on a Qwiic cable with its green LED on">

One more thing I learned the hard way: plugging the PiTFT onto the header while the Pi was powered crashed it (red LED only). Nothing was damaged, but hats go on with the power off.

---

## Part C: Shared Garden

### 1. Project description

Shared Garden is Alex's design. Three people raise one plant on a shared screen, each with one job. One tips a watering can by turning a rotary encoder. One spreads mulch by wiggling a joystick. One holds a button to bring out the sun. The plant only accepts them in that order, water then mulch then sun, and three rounds in order make it bloom. Anyone acting out of turn withers it and everyone starts over. Nobody can win alone and anybody can ruin it, so the players end up watching the screen and each other.

Alex built the game, the laptop server and all three station roles alone, with one Pi and phone pages standing in for the other two. What I added is a second real Pi: mine runs the water station, so in the user test two of the three stations were physical sensors on Pis and only the sun was a phone. The full description, the game rules and the laptop side are in [Alex's write-up](https://github.com/Ne8ula/Interactive-Lab-Hub/tree/Fall2026/Lab%206).

### 2. Architecture diagram

```text
INPUT                              COMMUNICATION                  COMPUTATION                 OUTPUT

My Pi 5 (water)
  rotary encoder ─── I2C 0x36 ──┐
                                ├── MQTT IDD/xiong-lab6/garden/water ──┐
Alex's Pi 4 (mulch)             │                                      │
  joystick ──────── I2C 0x20 ───┤── MQTT .../garden/mulch ─────────────┤
                                │                                      ▼
Phone page (sun)                │                            Course broker ──MQTT──▶ Alex's laptop, Flask
  hold button ── HTTP ── laptop ┴── MQTT .../garden/sun ───▶  farlab:1883           · checks the order
                                                                   │                · fills the meters
                                                                   │                · counts rounds
                                         MQTT .../garden/state ◀───┘                · wither / bloom
                                                 │                                        │
                                                 ▼                                        ▼
                                       Each Pi's Mini PiTFT:                    Browser: animated plant,
                                       "WATER tilt 40% wait: ..."               whose turn, MQTT panel
```

Input is a sensor on each Pi. Computation is on Alex's laptop, which subscribes to the three station topics, runs the rules and publishes whose turn it is back out on `garden/state`. Output is the browser page on the laptop and each Pi's own small screen, which subscribes to `garden/state` and shows its tilt and whether it is its turn.

### 3. Build documentation

**My station.** Raspberry Pi 5 with the Adafruit Mini PiTFT, Adafruit I2C rotary encoder (seesaw, `0x36`) on the PiTFT's Qwiic port. Turning the encoder clockwise tips the can ten points per click, 0 to 100, and the encoder's NeoPixel turns blue as it tips.

<img src="media/part-c-water-station-screen.jpeg" width="500" alt="My Pi 5 running the water station: the PiTFT says WATER tilt 100 percent, the encoder's light is blue">

**Topics.** Team namespace `IDD/xiong-lab6`. My Pi publishes on the first row and subscribes to the last.

| Topic | Sent by | Example | Meaning |
|---|---|---|---|
| `IDD/xiong-lab6/garden/water` | my Pi | `{"tilt": 60, "from": "pi"}` | how far the can is tipped, 0 to 100; pours from 30 up |
| `IDD/xiong-lab6/garden/mulch` | Alex's Pi | `{"amount": 3, "from": "pi"}` | joystick travel since the last message |
| `IDD/xiong-lab6/garden/sun` | phone page via the laptop | `{"on": true, "from": "phone"}` | whether the button is held |
| `IDD/xiong-lab6/garden/state` | laptop | `{"mode": "growing", "step": "water", ...}` | whose turn it is; the Pis subscribe |

Every station sends on change and once a second as a heartbeat, so the laptop can tell a quiet station from a dead one.

**Evidence that my Pi publishes.** The station's terminal as I turned the encoder, and the same messages arriving on the course viewer with `"from": "pi"`:

![Station terminal: MQTT out IDD/xiong-lab6/garden/water tilt 40, 70, 90, 100, sent](media/part-c-water-station-terminal.png)

![Course MQTT viewer showing IDD/xiong-lab6/garden/water tilt 100 from pi](media/part-c-water-station-viewer.png)

**Code.** The station code is Alex's, [pi_publisher.py](https://github.com/Ne8ula/Interactive-Lab-Hub/blob/Fall2026/Lab%206/pi_publisher.py) and [common.py](https://github.com/Ne8ula/Interactive-Lab-Hub/blob/Fall2026/Lab%206/common.py); the laptop server, the rules and the browser page are in their repo too. The copy my Pi ran is in [station/](station/) here, with one change explained below. The encoder's position becomes tilt like this:

```python
position = sign * encoder.position
tilt = max(0, min(100, tilt + TILT_STEP * (position - last)))   # 10 per click
```

**The one change I made: the screen's chip select.** On my Pi the station started with `No Mini PiTFT ('GPIO busy'); running without a screen`. It wasn't a permissions problem (same error as root) and no process held the pins (`gpioinfo` showed 22 to 25 unused). The pin that was busy was CE0: `gpioinfo` listed GPIO8 as `"spi0 CS0" [used]`, held by the kernel's SPI driver, and Alex's code claimed that same pin as a plain GPIO for the display's chip select. On their Pi 4 that works. My own screen script from Lab 2 drives the PiTFT's chip select from `D5` instead, so I changed that one word in my copy:

```diff
-        tft = st7789.ST7789(board.SPI(), cs=digitalio.DigitalInOut(board.CE0),
+        tft = st7789.ST7789(board.SPI(), cs=digitalio.DigitalInOut(board.D5),
```

Alex then made the station pick the pin by board, so the current upstream version runs on both Pis unchanged.

**Handing my Pi to Alex.** The user test happened at the maker lab while I couldn't be there, so I left the Pi there and set it up for Alex to run without me: a separate `alex` account in the `i2c`, `spi`, `gpio` and `video` groups, one sudoers rule that lets it stop and start the boot-screen service and nothing else, the station code and its venv in that account's home, and the campus wifi already saved. The Pi shows its IP on the PiTFT at boot, so Alex could ssh in, stop the boot screen and run `pi_publisher.py --role water`. The account goes away when I get the Pi back.

### 4. User testing

Alex ran the test at the maker lab on 2026-11-12 with two people from their Product Studio team, neither on this project and neither had used a Pi or these sensors before. My Pi 5 ran the water station, Alex's Pi 4 ran mulch, a phone ran sun. Tester 1 turned the encoder on my Pi, tester 2 held the joystick. Alex wrote down their answers; the full section and the video are in [Alex's write-up](https://github.com/Ne8ula/Interactive-Lab-Hub/tree/Fall2026/Lab%206#4-user-testing), video at [user-test.mp4](https://github.com/Ne8ula/Interactive-Lab-Hub/blob/Fall2026/Lab%206/evidence/user-test.mp4?raw=true).

<img src="media/user-test.jpg" width="500" alt="Still from the user test video: one tester turning the rotary encoder on my Pi, another holding the joystick, the garden on a laptop beside them">

What they thought before trying: the display was easy to read and the hint line told everybody what to do, but the hardware was the confusing part. They had never seen an encoder or a Qwiic joystick, so the parts themselves did not say "watering can" or "mulch". They did not know the goal at the start and followed the prompts, working out the order as they went. Nobody treated it as a competition.

What surprised them: the plant withered on their first try, and the display said which step had come at the wrong time, so they saw the mistake straight away. After the first round they got into a rhythm and bloomed on their second try. They were also surprised how little delay there was between moving a sensor and seeing it on the display, given every message goes out to the course broker and back.

What they would change: simplify the display to just the plant and the hint, since the step cards and the MQTT panel were extra to them. Make the stations look like what they stand for. Make the Pi's own screen simpler and more instructional.

### 5. Reflection

**What worked well.** Alex's station code ran on my Pi 5 with one pin change, and after that the game didn't care which Pi was which. The testers withered once and bloomed on their second try with nobody explaining the rules.

**Challenges with distributed interaction.** Everything has to agree on what a message means, and the three stations each send a different kind of number. The part I ran into was people. The test had to happen in a crunch, at the maker lab, without me, so the Pi had to work for Alex with nobody who set it up in the room. Deciding what his account could do took longer than I expected: enough to run the station and stop the boot screen, and nothing else.

**How the sensor events worked.** The encoder on my Pi turns clicks into tilt, 10 per click, and the station publishes on change plus once a second. The laptop decides when tilt counts as pouring, so the Pi stays dumb and the rule lives in one place. `garden/state` coming back to the PiTFT is what let the screen show whose turn it was.

**What I would improve.** Make the stations look like what they are, a can on the encoder. Get a working color sensor for Part B. Test the station on my Pi and do the handoff a day earlier instead of the night before.

**Where the computation happened and why.** On Alex's laptop, because it's the only place that sees all three inputs. The Pis just report sensors, so a phone could stand in for one and my station could change without touching the rules. The cost is that if the laptop or the broker goes down, the garden stops. It still felt instant to the testers.
