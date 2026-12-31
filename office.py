"""What pets wear and bring in work mode: ties, glasses, a bag, a laptop and something of their own."""
import math
from collections import namedtuple

import cairo

import pets as P

# tie: "neat", "loose", "open" (just an open collar) or None. bag: carried while walking.
Look = namedtuple("Look", "tie glasses bag", defaults=(None, False, False))
TIES = {"dog": "#3F73C4", "cat": "#D9536A", "bunny": "#7A62C9", "fox": "#2F8F83", "penguin": "#E2574C", "frog": "#E07A2F",
        "panda": "#D9536A", "redpanda": "#2F7FA8", "hamster": "#5A67C9", "owl": "#2C8763", "turtle": "#C2571A", "monkey": "#C9871F"}
GLASSES = ("dog", "owl", "fox", "frog", "panda", "turtle")
CHIN = {"frog": 39, "turtle": 38, "penguin": 43, "owl": 42, "bunny": 47}
METAL, WOOD = P.rgb("#4A4658"), P.rgb("#4A3A48")
MUG = "#F2F0F6"


def box(p, x, y, w, h, r, colour, outline=3):
    c = p.c
    c.new_sub_path()
    for cx, cy, a in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)):
        c.arc(cx, cy, r, math.radians(a), math.radians(a + 90))
    c.close_path()
    p.finish(colour, outline)


def shape(p, pts, colour, outline=3, shade=True):
    p.c.move_to(*pts[0])
    for x, y in pts[1:]:
        p.c.line_to(x, y)
    p.c.close_path()
    p.finish(colour, outline, shade)


# ---- clothes, drawn in the head's own space -------------------------------
def tie(p, pet, style, turn):
    """The collar and tie. They go on before the head, so the chin rests on them."""
    c, line, colour = p.c, p.line, TIES[pet]
    dark = P.mix(colour, "#1A1020", 0.5)
    c.save()
    c.translate(turn * 9, CHIN.get(pet, 44))
    c.scale(1 - turn * 0.18, 1)              # seen a little from the side
    p.line = dark
    if style != "neat":
        if style == "loose":                 # the band shows once the knot hangs low
            for side in (-1, 1):
                p.limb(side * 13, -4, 0, 9, 3, colour)
        for side in (-1, 1):                 # the collar, undone and folded outwards
            shape(p, P.flip_points([(5, -4), (20, -7), (25, 3), (13, 11)], side), "#FFFFFF", 2.6, False)
    else:
        for side in (-1, 1):
            shape(p, P.flip_points([(0, -3), (17, -6), (13, 8), (3, 4)], side), "#FFFFFF", 2.6, False)
    if style != "open":
        if style == "loose":
            c.translate(1, 9)
            c.rotate(0.12)
        blade = [(-5, 6), (5, 6), (10, 30), (0, 39), (-10, 30)]
        shape(p, blade, colour)
        c.save()
        c.move_to(*blade[0])
        for x, y in blade[1:]:
            c.line_to(x, y)
        c.clip()
        for y in (13, 23, 33):
            p.limb_plain(-14, y + 5, 14, y - 6, 3, P.mix_hex(colour, "#FFFFFF", 0.45))
        c.restore()
        shape(p, [(-7, -3), (7, -3), (5, 8), (-5, 8)], colour)
    p.line = line
    c.restore()


def glasses(p, turn):
    """Round glasses, wherever this pet's eyes were just drawn."""
    gap, y, size = p.eyes
    c, line = p.c, p.line
    p.line = P.rgb("#33293D")
    r = min(17 * max(size, 0.9), gap - 3)
    left, right = (side * gap + turn * 15 - turn * 4 * (side > 0) for side in (-1, 1))
    for x in (left, right):
        p.oval_path(x, y, r, r)
        c.set_source_rgb(*p.line)
        c.set_line_width(3.4)
        c.stroke()
        c.arc(x, y, r - 4.5, math.radians(200), math.radians(245))     # a glint
        c.set_source_rgba(1, 1, 1, 0.75)
        c.set_line_width(2.4)
        c.stroke()
    p.curve(left + r, y - 1, (left + right) / 2, y - 6, right - r, y - 1, 3.4)
    p.line = line


def bag(p, x, y):
    """A briefcase at the pet's side, with its middle at x, y."""
    c, line = p.c, p.line
    p.line = P.rgb("#4B3220")
    c.arc(x, y - 14, 8, math.pi, 0)
    c.set_source_rgb(*p.line)
    c.set_line_width(4)
    c.stroke()
    box(p, x - 21, y - 14, 42, 27, 6, "#A8744A", 3.4)
    p.limb_plain(x - 19, y - 4, x + 19, y - 4, 3, "#4B3220")
    box(p, x - 4.5, y - 8, 9, 9, 2, "#FFD257", 2.4)
    p.line = line


# ---- the desk: a picture of its own, so it stays put when the pet hops -----
def desk(pet, size, lid=1.0, hands=(0, 0)):
    """The laptop and the pet's own thing. lid is 0 (shut) to 1; hands is how far each paw is up, or None to hide them."""
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    c = cairo.Context(surface)
    c.scale(size / P.UNITS, size / P.UNITS)
    p, k = P.Pen(c, P.PETS[pet]["line"]), P.PETS[pet]
    if hands and lid > 0.5:
        for side, up in zip((-1, 1), hands):
            p.oval(100 + side * 35, 178 - up * 4, 9, 8, k["dark"] if pet in (*P.DARK_PAWS, *P.BIRDS) else k["main"])
    p.line = METAL
    if lid > 0.05:
        tall = 27 * lid
        box(p, 67, 187 - tall, 66, tall, min(5, tall / 2), "#D5DAE6", 3.2)
        if lid > 0.5:
            c.save()
            c.translate(100, 187 - tall * 0.5)
            c.scale(1, lid)
            p.oval(0, 3, 5.4, 4.3, "#FFFFFF", outline=0, shade=False)
            for x, y in ((-5.4, -2.4), (-2, -5.6), (2, -5.6), (5.4, -2.4)):
                p.oval(x, y, 1.9, 2.4, "#FFFFFF", outline=0, shade=False)
            c.restore()
    box(p, 61, 185.5, 78, 6.5, 3, "#B4BBCB")
    p.line = WOOD
    THINGS[pet](p, 30, 191)
    return P.to_image(surface)


def steam(p, x, y):
    c = p.c
    for dx in (-5, 5):
        c.move_to(x + dx, y)
        c.curve_to(x + dx - 5, y - 6, x + dx + 5, y - 10, x + dx, y - 17)
        c.set_source_rgba(0.45, 0.42, 0.52, 0.55)
        c.set_line_width(2.6)
        c.stroke()


def mug(p, x, y):
    c = p.c
    c.arc(x - 13, y - 13, 7, 0, P.TAU)
    c.set_source_rgb(*p.line)
    c.set_line_width(4)
    c.stroke()
    box(p, x - 12, y - 26, 24, 26, 4, MUG)
    p.oval(x, y - 25, 10, 2.6, "#6B4226", outline=0, shade=False)


def coffee(p, x, y):
    steam(p, x, y - 31)
    mug(p, x, y)


def tea(p, x, y):
    steam(p, x, y - 22)
    p.oval(x, y - 3, 18, 3.5, "#E9E4EE", outline=3)
    box(p, x - 12, y - 19, 24, 16, 7, "#8CC7B5")
    p.oval(x, y - 18, 9.5, 2.4, "#C98A3C", outline=0, shade=False)


def bamboo(p, x, y):
    for dx, tall in ((-5, 30), (4, 38)):
        p.limb(x + dx, y - 18, x + dx * 1.5, y - 18 - tall, 4.5, "#8CC65E")
        for k in (0.4, 0.75):
            jx, jy = x + dx * (1 + k / 2), y - 18 - tall * k
            p.limb_plain(jx - 2.5, jy, jx + 2.5, jy, 2, "#4E8A35")
        p.oval(x + dx * 1.5 + 8, y - 20 - tall, 8, 3.4, "#A5DB74", rot=-0.5, outline=2.6)
    mug(p, x, y)


def notes(p, x, y):
    c = p.c
    for dx, dy, rot, colour in ((-3, 0, -0.14, "#FF9DB8"), (2, -3, 0.1, "#8FD0F5"), (0, -6, -0.04, "#FFE36B")):
        c.save()
        c.translate(x + dx, y - 15 + dy)
        c.rotate(rot)
        box(p, -14, -14, 28, 28, 2, colour, 2.8)
        if dy == -6:
            for ly, lx in ((-6, 8), (0, 8), (6, 3)):
                p.limb_plain(-8, ly, lx, ly, 2.4, "#8A7430")
        c.restore()


def bone(p, x, y):
    y -= 11
    knobs = [(x + sx * 13, y + sy * 5) for sx in (-1, 1) for sy in (-1, 1)]
    for kx, ky in knobs:
        p.oval(kx, ky, 6.5, 6, "#FFF8EA", outline=3)
    box(p, x - 13, y - 5, 26, 10, 3, "#FFF8EA")
    p.limb_plain(x - 12, y, x + 12, y, 7, "#FFF8EA")
    for kx, ky in knobs:                      # hide the lines where the parts meet
        p.oval(kx, ky, 4.6, 4.2, "#FFF8EA", outline=0, shade=False)


def yarn(p, x, y):
    p.oval(x, y - 16, 16, 16, "#F07F9E", outline=3)
    for d in (-9, -1, 7):
        p.curve(x - 12, y - 16 + d, x, y - 24 + d, x + 13, y - 14 + d, 2.2, "#B84A6C")
    p.curve(x + 8, y - 3, x + 18, y + 2, x + 24, y - 3, 2.6, "#D9628A")


def carrots(p, x, y):
    c = p.c
    for dx, rot in ((-5, -0.2), (5, 0.18)):
        c.save()
        c.translate(x + dx, y - 22)
        c.rotate(rot)
        for lx in (-4, 0, 4):
            p.limb_plain(lx * 0.5, -20, lx * 1.4, -32, 3.4, "#6DB554")
        p.blob([(-6, -20), (6, -20), (4, 2), (-4, 2)], "#FF9A45", 2.8)
        c.restore()
    box(p, x - 13, y - 24, 26, 24, 4, "#7FB7E8")


def folders(p, x, y):
    for i, (colour, dx) in enumerate((("#6FA8DC", 0), ("#FFD257", 3), ("#8ED1A5", -2))):
        top = y - 8 - i * 8.5
        box(p, x - 17 + dx, top, 34, 8, 2, colour, 2.8)
        p.limb_plain(x - 10 + dx, top + 4, x + dx, top + 4, 2.6, "#FFFFFF")


def iced_drink(p, x, y):
    c = p.c
    p.limb(x + 3, y - 22, x + 9, y - 46, 2.5, "#FF6F7F")
    shape(p, [(x - 13, y - 31), (x + 13, y - 31), (x + 10, y), (x - 10, y)], "#BFE6F7")
    for dx, dy, rot in ((-4, -20, 0.2), (4, -12, -0.3)):
        c.save()
        c.translate(x + dx, y + dy)
        c.rotate(rot)
        box(p, -4.5, -4.5, 9, 9, 2, "#F4FCFF", 1.8)
        c.restore()


def plant(p, x, y):
    c = p.c
    for rot, tall in ((-0.7, 17), (0, 25), (0.7, 17)):
        c.save()
        c.translate(x, y - 18)
        c.rotate(rot)
        p.oval(0, -tall * 0.6, 5.5, tall * 0.6, "#5DB06A", outline=2.8)
        c.restore()
    shape(p, [(x - 13, y - 20), (x + 13, y - 20), (x + 9, y), (x - 9, y)], "#D9794E")


def cuddly_toy(p, x, y):
    P.toy(p, x, y - 20, 0.95, -0.08)


def alarm_clock(p, x, y):
    for side in (-1, 1):
        p.oval(x + side * 10, y - 33, 6, 5, "#FFB43F", rot=side * 0.6, outline=2.8)
        p.limb(x + side * 9, y - 5, x + side * 12, y - 1, 2, "#E2596B")
    p.oval(x, y - 17, 15, 15, "#E2596B", outline=3)
    p.oval(x, y - 17, 10.5, 10.5, "#FFFFFF", outline=0, shade=False)
    for dx, dy in ((0, -7), (5, 3)):
        p.limb_plain(x, y - 17, x + dx, y - 17 + dy, 2.6, "#33293D")


THINGS = {"dog": bone, "cat": yarn, "bunny": carrots, "fox": folders, "penguin": iced_drink, "frog": plant, "panda": bamboo,
          "redpanda": tea, "hamster": notes, "owl": coffee, "turtle": alarm_clock, "monkey": cuddly_toy}
