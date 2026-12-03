"""Check the ring and the distance sensor on their own, before node.py uses them.

    python parts_test.py ring     # one pixel goes round, then the glow, then a 10 s fade
    python parts_test.py sensor   # prints the distance; Ctrl-C stops

Uses the same Ring and distance_sensor as node.py, so a pass here means the
box will drive them the same way.
"""
import sys
import time

from node import NEAR_CM, RING_PIXELS, RING_THERE, Ring, distance_sensor


def test_ring():
    ring = Ring()
    print("one pixel going round twice: check every pixel lights")
    for step in range(RING_PIXELS * 2):
        ring.pixels.fill((0, 0, 0, 0))
        ring.pixels[step % RING_PIXELS] = (0, 0, 0, 120)
        ring.pixels.show()
        time.sleep(0.08)
    print(f"the 'there' glow, level {RING_THERE}, for 5 s: is it bright enough through paper?")
    ring.glow(RING_THERE)
    time.sleep(5)
    print("the 'just left' fade, sped up to 10 s (2 min on the box)")
    for tenth in range(100, -1, -1):
        ring.glow(round(RING_THERE * tenth / 100))
        time.sleep(0.1)
    print("dark. done")


def test_sensor():
    read = distance_sensor()
    print(f"sit down, lean back, walk away. 'near' is under {NEAR_CM} cm. Ctrl-C stops")
    while True:
        distance = read()
        if distance is not None:
            label = "near" if distance < NEAR_CM else "far"
            print(f"{distance:7.1f} cm  {label}", flush=True)
        time.sleep(0.05)


if __name__ == "__main__":
    tests = {"ring": test_ring, "sensor": test_sensor}
    if len(sys.argv) != 2 or sys.argv[1] not in tests:
        sys.exit(__doc__)
    try:
        tests[sys.argv[1]]()
    except KeyboardInterrupt:
        pass
