"""Laser-cut file for one Akvar box. Units: mm.
Material: 3 mm corrugated, white side UP, so every panel is drawn as seen from outside.
Red = cut, nothing else (any mark would land on the white outside).
Trotec Speedy 400, preset "Maker LAB Cardboard 3mm" (cut P100 V2.5, as in Lab 4).
Cut the sheet twice for two boxes.

Run: python3 make_box.py [button_hole_mm] [thickness_mm]
"""
import sys
from pathlib import Path

BUTTON_HOLE = float(sys.argv[1]) if len(sys.argv) > 1 else 14.5  # cap 13 mm at its widest ring + 1.5 mm play (Dec 6)
T = float(sys.argv[2]) if len(sys.argv) > 2 else 3              # wall thickness

# Outside size. Face and back are full size; sides sit between them;
# top and bottom sit inside all four walls, so every outside edge is flush.
W, H, D = 120, 180, 100
IW, ID = W - 2 * T, D - 2 * T

RING_WIN, RING_Y = 52, 62        # ring window: diameter, centre down from the top edge
SENSOR_WIN, SENSOR_Y = 10, 118   # sensor window
MOUNT, MOUNT_HOLE = 64, 10       # ring mount square, centre hole for the ring's wires
SPACER_W, SPACERS = 10, 8        # strips stacked behind the mount, 3 mm per layer
SHELF_D = 50                     # button shelf, depth from the face
BUTTON_FROM_FACE = 25            # hole centre, from the face edge of the top
SPK_W, SPK_H, SPK_FROM_FACE, SPK_TOP = 50, 90, 10, 40  # speaker area on each side wall
SLOT_W, SLOT_PITCH, SLOT_H = 4, 8, 60                  # grille slots over the speaker
NOTCH_W, NOTCH_H, NOTCH_X = 16, 30, 17                 # power cable notch, back panel
# Pi on the back panel: nylon M2.5 x 12 screws from outside (washer), nut clamping the
# cardboard, a spacer nut, the board, a nut on top. About 4 mm under the board.
# Holes 3.5 mm in from the board edges, 58 mm apart along it (at the end away
# from the USB ports) and 49 mm across. Board 1 mm from the side wall, 10 mm off the floor.
PI_HOLE, PI_ALONG, PI_ACROSS, PI_INSET = 3, 58, 49, 3.5
PI_WALL_GAP, PI_FLOOR_GAP, PI_DEPTH = 1, 10, 30  # PI_DEPTH: board, parts and nuts, from the back
GAP, SHEET_MAX_W = 5, 460

CUT = 'fill="none" stroke="#FF0000" stroke-width="0.01"'
OUT = Path(__file__).parent


def rect(x, y, w, h):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" {CUT}/>\n'


def circle(cx, cy, d):
    return f'<circle cx="{cx}" cy="{cy}" r="{d / 2}" {CUT}/>\n'


def face():
    return circle(W / 2, RING_Y, RING_WIN) + circle(W / 2, SENSOR_Y, SENSOR_WIN)


def back():
    # Seen from outside the back, the Pi's power plug side is on the LEFT.
    # The notch is cut up from the bottom edge, so the outline is one path.
    a, b, top = NOTCH_X - NOTCH_W / 2, NOTCH_X + NOTCH_W / 2, H - NOTCH_H
    outline = (f'<path d="M 0 0 H {W} V {H} H {b} V {top} H {a} V {H} H 0 Z" {CUT}/>\n')
    air_high = rect(20, 8, 80, 5)     # above the audio stick
    air_low = rect(30, 150, 20, 5)    # between the cable notch and the Pi
    # Seen from outside, the Pi is against the RIGHT wall, card end down.
    edge_x, bottom_y = W - T - PI_WALL_GAP, H - T - PI_FLOOR_GAP
    xs = (edge_x - PI_INSET, edge_x - PI_INSET - PI_ACROSS)
    ys = (bottom_y - PI_INSET, bottom_y - PI_INSET - PI_ALONG)
    pi = "".join(circle(x, y, PI_HOLE) for x in xs for y in ys)
    return outline + air_high + air_low + pi


def side(face_on_left):
    # Grille slots over the speaker; the face edge is on the left or right seen from outside.
    x0 = SPK_FROM_FACE if face_on_left else ID - SPK_FROM_FACE - SPK_W
    n = int((SPK_W + SLOT_PITCH - SLOT_W) // SLOT_PITCH)
    start = x0 + (SPK_W - (n - 1) * SLOT_PITCH - SLOT_W) / 2
    y = SPK_TOP + (SPK_H - SLOT_H) / 2
    return "".join(rect(start + i * SLOT_PITCH, y, SLOT_W, SLOT_H) for i in range(n))


def top():
    # Drawn from above with the face edge at the BOTTOM of the drawing.
    return circle(IW / 2, ID - BUTTON_FROM_FACE, BUTTON_HOLE)


def mount():
    return circle(MOUNT / 2, MOUNT / 2, MOUNT_HOLE)


def nothing():
    return ""


PARTS = [  # name, width, height, inner features; outlines are added below
    ("face", W, H, face), ("back", W, H, back),
    ("left side", ID, H, lambda: side(face_on_left=False)),
    ("right side", ID, H, lambda: side(face_on_left=True)),
    ("top", IW, ID, top), ("bottom", IW, ID, nothing),
    ("button shelf", IW, SHELF_D, nothing), ("ring mount", MOUNT, MOUNT, mount),
] + [(f"spacer {i + 1}", MOUNT, SPACER_W, nothing) for i in range(SPACERS)]


def pack(parts):
    x = y = GAP
    row_h, placed = 0, []
    for p in parts:
        if x + p[1] + GAP > SHEET_MAX_W:
            x, y, row_h = GAP, y + row_h + GAP, 0
        placed.append((p, x, y))
        x, row_h = x + p[1] + GAP, max(row_h, p[2])
    width = max(px + p[1] for p, px, _ in placed) + GAP
    return placed, width, y + row_h + GAP


def write(name, w, h, body):
    (OUT / name).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" '
        f'viewBox="0 0 {w} {h}">\n{body}</svg>\n')


def sheet(parts):
    placed, sw, sh = pack(parts)
    cut, labels = "", ""
    for (name, w, h, feat), x, y in placed:
        shape = feat()
        if name != "back":                  # back draws its own outline with the notch
            shape = rect(0, 0, w, h) + shape
        cut += f'<g transform="translate({x} {y})">\n{shape}</g>\n'
        labels += (f'<text x="{x + w / 2}" y="{y + h / 2}" font-size="5" text-anchor="middle" '
                   f'font-family="sans-serif">{name}</text>\n')
    return placed, sw, sh, cut, labels


placed, sw, sh, cut, labels = sheet(PARTS)
# Recut of single panels: the face and the top, the two that changed or burned on Dec 6.
_, rw, rh, recut, _ = sheet([p for p in PARTS if p[0] in ("face", "top")])

# Checks that the features stay inside their panels.
assert RING_Y - RING_WIN / 2 > 0 and SENSOR_Y + SENSOR_WIN / 2 < H
assert MOUNT > RING_WIN, "ring mount must cover the window"
assert SPK_FROM_FACE + SPK_W < ID - PI_DEPTH, "speaker reaches the Pi at the back"
assert W - T - PI_WALL_GAP - PI_INSET - PI_ACROSS - PI_HOLE / 2 > 50 + 2, "Pi hole hits the low air slot"
assert NOTCH_X - NOTCH_W / 2 > T, "notch cuts into the side wall's edge"
assert ID - BUTTON_FROM_FACE + BUTTON_HOLE / 2 < ID

write("akvar-box-cut.svg", sw, sh, cut)
write("akvar-box-labelled.svg", sw, sh, cut + labels)   # for reading only, never cut this one
write("akvar-face-top-cut.svg", rw, rh, recut)
print(f"face and top only: {rw:.0f} x {rh:.0f} mm")
print(f"sheet {sw:.0f} x {sh:.0f} mm, wall {T} mm, button hole {BUTTON_HOLE} mm")
for (name, w, h, _), _, _ in placed:
    print(f"  {name}: {w:g} x {h:g}")
