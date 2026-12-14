"""Laser-cut files for the Pace Gate cloche. Units: mm.
Red = cut, blue = score (low power, don't cut through).
Re-run with the real bowl diameter: python3 make_svgs.py 150
"""
import sys
from pathlib import Path

BOWL = float(sys.argv[1]) if len(sys.argv) > 1 else 150  # bowl rim diameter, mm
BASE = 300
LID_D = BOWL + 50            # half-circle side diameter = lid footprint front-to-back
LID_W = BOWL + 50            # arch width, left to right
ARCH_L = round(1.6 * LID_D)  # sheet length that bends over the half-circles (~pi/2 * D)
BLOCK, TAB, BACK_GAP = 40, 30, 30

CUT = 'fill="none" stroke="#FF0000" stroke-width="0.01"'
SCORE = 'fill="none" stroke="#0000FF" stroke-width="0.01"'
OUT = Path(__file__).parent


def svg(name, w, h, body):
    (OUT / name).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" '
        f'viewBox="0 0 {w} {h}">\n{body}</svg>\n')


def rect(x, y, w, h, style=CUT):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" {style}/>\n'


def half_circle(x, y, d):
    r = d / 2
    return f'<path d="M {x} {y + r} A {r} {r} 0 0 1 {x + d} {y + r} Z" {CUT}/>\n'


# Sheet 1: base, with scored assembly marks. Back edge is the top of the drawing.
lid_x = (BASE - LID_W) / 2
body = rect(0, 0, BASE, BASE)
body += rect(lid_x, BACK_GAP, LID_W, LID_D, SCORE)                      # where the closed lid lands
body += f'<circle cx="{BASE / 2}" cy="{BACK_GAP + LID_D / 2}" r="{BOWL / 2}" {SCORE}/>\n'  # bowl
body += rect(lid_x - BLOCK, BACK_GAP, BLOCK, BLOCK, SCORE)              # D servo block (back-left)
body += rect(lid_x + LID_W, BACK_GAP, BLOCK, BLOCK, SCORE)              # E hinge block (back-right)
sensor_y = BACK_GAP + LID_D + 5
body += rect(BASE / 2 - TAB / 2, sensor_y, TAB, TAB, SCORE)             # F sensor tab
assert sensor_y + TAB <= BASE, f"bowl too big: sensor tab falls off the {BASE} mm base"
assert LID_W + 2 * BLOCK <= BASE, f"bowl too big: lid + blocks wider than {BASE} mm"
svg("sheet1-base.svg", BASE, BASE, body)

# Sheet 2: lid arch, scored every 20 mm across its length so it bends into an arch.
body = rect(0, 0, ARCH_L, LID_W)
body += "".join(f'<line x1="{x}" y1="0" x2="{x}" y2="{LID_W}" {SCORE}/>\n'
                for x in range(20, ARCH_L, 20))
svg("sheet2-lid-arch.svg", ARCH_L, LID_W, body)

# Sheet 3: two lid sides, 8 block layers (4 for D, 4 for E), sensor tab.
gap = 10
body = half_circle(0, 0, LID_D) + half_circle(LID_D + gap, 0, LID_D)
row_y = LID_D / 2 + gap
for i in range(8):
    body += rect(i * (BLOCK + gap), row_y, BLOCK, BLOCK)
body += rect(8 * (BLOCK + gap), row_y, TAB, TAB)
w = max(2 * LID_D + gap, 8 * (BLOCK + gap) + TAB)
svg("sheet3-sides-blocks.svg", w, row_y + BLOCK, body)

print(f"bowl {BOWL} mm -> lid {LID_W} x {LID_D} mm, arch sheet {ARCH_L} x {LID_W} mm")
for f in sorted(OUT.glob("*.svg")):
    print(f.name)
