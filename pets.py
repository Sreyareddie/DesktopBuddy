"""The pets, drawn as smooth cartoon shapes on a 200x200 canvas.

render(pet, size, pose, t) returns a PIL RGBA image, where t is the time in
seconds. Poses: sit, blink, yawn, happy (facing you) and walk (heading right).
"""
import math
import random

import cairo
from PIL import Image

UNITS = 200
GROUND = 192               # where the feet touch, in canvas units
PETS = {
    "dog":     dict(name="Biscuit", main="#E9B06C", dark="#B8743A", light="#FFF1DA", line="#6B3F22"),
    "cat":     dict(name="Pixel",   main="#A9B3C9", dark="#7C88A3", light="#F5F7FC", line="#414A63"),
    "bunny":   dict(name="Clover",  main="#FBF1EE", dark="#E8D3CF", light="#FFFFFF", line="#8A6670"),
    "fox":     dict(name="Ember",   main="#F78D45", dark="#6B382B", light="#FFF6EA", line="#74331C"),
    "penguin": dict(name="Waddles", main="#4A5F8A", dark="#384A70", light="#FBFDFF", line="#222F4D"),
    "frog":    dict(name="Mochi",   main="#8AD36C", dark="#62B14C", light="#ECF9CC", line="#2F6B37"),
    "panda":   dict(name="Bao",     main="#FBFAF8", dark="#45434F", light="#FFFFFF", line="#35333F"),
    "redpanda": dict(name="Maple",  main="#D9683A", dark="#5B3028", light="#FFF4E6", line="#5E2A1C"),
    "hamster": dict(name="Peanut",  main="#F3C27E", dark="#DFA25A", light="#FFF8EC", line="#80532B"),
    "owl":     dict(name="Hoot",    main="#A98467", dark="#86644B", light="#F8EBD8", line="#4E3727"),
    "turtle":  dict(name="Shelly",  main="#A6D989", dark="#7FBF68", light="#F6F3CF", line="#3C6640", shell="#B98650"),
    "monkey":  dict(name="Momo",    main="#B48E68", dark="#8A6546", light="#FBD9C7", line="#553823"),
}
PINK, BEAK, EYE, WHITE = "#FF9DB0", "#FFB43F", "#2A2130", "#FFFFFF"
TAU = 2 * math.pi
# Each pose repeats after this many seconds. All speeds below are multiples of
# the loop's base speed, so the first and last frames meet without a jump.
DARK_PAWS = ("fox", "panda", "redpanda")
TAILS = ("dog", "cat", "bunny", "fox", "redpanda", "monkey")
BIRDS = ("penguin", "owl")
LOOP = {"sit": TAU / 1.1, "blink": TAU / 1.1, "happy": TAU / 2.2, "walk": TAU / 11, "yawn": TAU / 1.1, "nap": TAU / 1.1,
        "habit": TAU / 1.1, "slide": TAU / 1.1, "surprise": TAU / 2.2, "shell": TAU / 1.1}
HABITS = ("panda", "hamster", "owl")      # those with something to do while you read


def rgb(c):
    return tuple(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))


def mix(c, other, k):
    return tuple(a + (b - a) * k for a, b in zip(rgb(c), rgb(other)))


class Pen:
    def __init__(self, c, line):
        self.c, self.line, self.wear = c, rgb(line), None
        self.look, self.eyes = None, None    # work clothes, and where the eyes are
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.set_line_cap(cairo.LINE_CAP_ROUND)

    def finish(self, colour, outline=4.0, shade=True):
        """Fill the current path softly lit from above, then outline it."""
        c = self.c
        if shade:
            x0, y0, x1, y1 = c.path_extents()
            g = cairo.LinearGradient(x0, y0, x0 + (x1 - x0) * 0.25, y1)
            g.add_color_stop_rgb(0, *mix(colour, "#FFFFFF", 0.22))
            g.add_color_stop_rgb(0.5, *rgb(colour))
            g.add_color_stop_rgb(1, *mix(colour, "#7A3E58", 0.13))
            c.set_source(g)
        else:
            c.set_source_rgb(*rgb(colour))
        if outline:
            c.fill_preserve()
            c.set_source_rgb(*self.line)
            c.set_line_width(outline)
            c.stroke()
        else:
            c.fill()

    def oval_path(self, x, y, rx, ry, rot=0):
        c = self.c
        c.save()
        c.translate(x, y)
        c.rotate(rot)
        c.scale(rx, ry)
        c.new_sub_path()
        c.arc(0, 0, 1, 0, TAU)
        c.restore()

    def oval(self, x, y, rx, ry, colour, rot=0, outline=4.0, shade=True):
        self.oval_path(x, y, rx, ry, rot)
        self.finish(colour, outline, shade)

    def blob(self, pts, colour, outline=4.0, shade=True):
        """A smooth closed curve through the given points."""
        self.blob_path(pts)
        self.finish(colour, outline, shade)

    def blob_path(self, pts):
        n = len(pts)
        self.c.move_to(*pts[0])
        for i in range(n):
            a, b, d, e = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
            self.c.curve_to(b[0] + (d[0] - a[0]) / 6, b[1] + (d[1] - a[1]) / 6,
                            d[0] - (e[0] - b[0]) / 6, d[1] - (e[1] - b[1]) / 6, *d)
        self.c.close_path()

    def limb(self, x0, y0, x1, y1, width, colour):
        """A rounded leg or tail with an outline."""
        c = self.c
        for w, col in ((width + 8, self.line), (width, rgb(colour))):
            c.move_to(x0, y0)
            c.line_to(x1, y1)
            c.set_line_width(w)
            c.set_source_rgb(*col)
            c.stroke()

    def curve(self, x0, y0, x1, y1, x2, y2, width=3.6, colour=None):
        c = self.c
        c.move_to(x0, y0)
        c.curve_to(x0 + (x1 - x0) * 2 / 3, y0 + (y1 - y0) * 2 / 3,
                   x2 + (x1 - x2) * 2 / 3, y2 + (y1 - y2) * 2 / 3, x2, y2)
        c.set_line_width(width)
        c.set_source_rgb(*(rgb(colour) if colour else self.line))
        c.stroke()

    def glow(self, x, y, rx, ry, colour, alpha):
        c = self.c
        c.save()
        c.translate(x, y)
        c.scale(rx, ry)
        g = cairo.RadialGradient(0, 0, 0.2, 0, 0, 1)
        g.add_color_stop_rgba(0, *rgb(colour), alpha)
        g.add_color_stop_rgba(1, *rgb(colour), 0)
        c.set_source(g)
        c.arc(0, 0, 1, 0, TAU)
        c.fill()
        c.restore()


def eyes(p, pose, gap, y, turn, size=1.0):
    p.eyes = gap, y, size
    for side in (-1, 1):
        # When the head turns, the far eye gets a little narrower.
        w = size * (1 - 0.18 * turn * (side > 0))
        x = side * gap + turn * 15 - turn * 4 * (side > 0)
        if pose in ("blink", "yawn"):
            p.curve(x - 9 * w, y, x, y + 8, x + 9 * w, y, 4)
        elif pose == "happy":
            p.curve(x - 10 * w, y + 4, x, y - 13, x + 10 * w, y + 4, 4.4)
        else:
            p.oval(x, y, 9.5 * w, 12.5 * size, EYE, outline=0, shade=False)
            p.oval(x + 3 * w, y - 5 * size, 3.8 * w, 4.6 * size, WHITE, outline=0, shade=False)
            p.oval(x - 3.5 * w, y + 5 * size, 1.9 * w, 2.2 * size, WHITE, outline=0, shade=False)


def cheeks(p, gap, y, turn, alpha=0.75):
    for side in (-1, 1):
        far = turn * (side > 0)
        p.glow(side * gap + turn * 11 - far * 12, y, 11 - far * 3, 8, "#FF7F98", alpha)


def mouth(p, x, y, happy, w=8):
    if happy:
        c = p.c
        c.move_to(x - w - 2, y)
        c.curve_to(x - w, y + 19, x + w, y + 19, x + w + 2, y)
        c.curve_to(x + 4, y + 4, x - 4, y + 4, x - w - 2, y)
        c.close_path()
        path = c.copy_path()
        c.set_source_rgb(*rgb("#8C2F45"))
        c.fill()
        c.save()
        c.append_path(path)
        c.clip()
        p.oval(x, y + 15, 7, 7, "#FF8FA3", outline=0, shade=False)
        c.restore()
        c.append_path(path)
        c.set_source_rgb(*p.line)
        c.set_line_width(3.2)
        c.stroke()
    else:
        p.curve(x - w, y, x - w / 2, y + 8, x, y, 3.2)
        p.curve(x, y, x + w / 2, y + 8, x + w, y, 3.2)


def yawn(p, x, y, size=1.0):
    p.oval(x, y, 8.5 * size, 10.5 * size, "#8C2F45", outline=3.2, shade=False)
    p.oval(x, y + 5 * size, 5 * size, 4 * size, "#FF8FA3", outline=0, shade=False)


def flip_points(pts, side):
    return [(x * side, y) for x, y in pts]


def head(p, pet, pose, turn, t, bounce=0):
    look = p.look
    if look and look.tie:
        office.tie(p, pet, look.tie, turn)
    bare_head(p, pet, pose, turn, t, bounce)
    if look and look.glasses:
        office.glasses(p, turn)
    if p.wear:
        wear(p, pet, p.wear, turn)


def bare_head(p, pet, pose, turn, t, bounce=0):
    """The head, centred on 0,0. turn goes from 0 (front) to 1 (looking right)."""
    k = PETS[pet]
    m, dk, lt = k["main"], k["dark"], k["light"]
    c = p.c
    happy = pose == "happy"
    fx = turn * 15
    twitch = max(0, math.sin(t * (2.2 if happy else 1.1))) ** 12 * 0.16

    if pet in ("cat", "fox"):
        for side in (-1, 1):
            c.save()
            c.translate(side * 33 + turn * 3, -30)
            c.rotate(side * (0.05 + (twitch if side > 0 else 0)) + bounce * 0.05)
            tall = 40 if pet == "fox" else 34
            outer = [(-20, 8), (-12, -tall * 0.6), (3, -tall), (13, -tall * 0.55), (21, 10)]
            p.blob(flip_points(outer, side), dk if pet == "fox" else m)
            inner = [(-9, 4), (-5, -tall * 0.42), (2, -tall * 0.68), (8, -tall * 0.36), (12, 6)]
            p.blob(flip_points(inner, side), m if pet == "fox" else PINK, outline=0)
            c.restore()
    elif pet == "bunny":
        for side in (-1, 1):
            c.save()
            c.translate(side * 21 + turn * 2, -34)
            c.rotate(side * (0.16 + (twitch if side > 0 else 0)) - turn * 0.38 - bounce * 0.14)
            p.oval(0, -28, 13, 36, m)
            p.oval(0, -25, 6.5, 25, PINK, outline=0)
            c.restore()
    elif pet == "frog":
        for side in (-1, 1):
            p.oval(side * 32 + turn * 9, -32, 20, 20, m)
    elif pet in ("panda", "hamster", "redpanda"):
        r, x, y = {"panda": (17, 39, -34), "hamster": (14, 36, -36), "redpanda": (18, 41, -31)}[pet]
        for side in (-1, 1):
            far = 1 - 0.15 * turn * (side > 0) + (twitch * 0.5 if side > 0 else 0)
            p.oval(side * x + turn * 3, y, r * far, r, {"panda": dk, "redpanda": lt}.get(pet, m))
            if pet != "panda":
                p.oval(side * x + turn * 3, y + 2, r * 0.55 * far, r * 0.55,
                       PINK if pet == "hamster" else dk, outline=0)
    elif pet == "monkey":
        for side in (-1, 1):
            far = 1 - 0.2 * turn * (side > 0) + (twitch * 0.5 if side > 0 else 0)
            p.oval(side * 55 - turn * 6, 4, 17 * far, 19, m)
            p.oval(side * 56 - turn * 6, 5, 10 * far, 12, lt, outline=0)
        p.blob([(-13, -40), (-10, -56), (-2, -50), (3, -62), (8, -51), (16, -54), (14, -40)], m)
    elif pet == "owl":
        for side in (-1, 1):
            p.blob(flip_points([(18, -34), (30, -46), (46, -60), (47, -40), (44, -20)], side), dk)

    # The skull
    rx, ry = {"frog": (60, 42), "penguin": (50, 46), "owl": (52, 45), "turtle": (47, 41),
              "hamster": (57, 45)}.get(pet, (55, 47))
    if pet == "fox":
        p.blob([(0, -45), (38, -36), (59, 2), (40, 32), (0, 47), (-40, 32), (-59, 2), (-38, -36)], m)
    else:
        p.oval(0, 0, rx, ry, m)

    # Markings stay inside the head
    c.save()
    p.oval_path(0, 0, rx - 2, ry - 2)
    c.clip()
    if pet == "dog":
        p.oval(26 + fx, -8, 23, 27, mix_hex(m, dk, 0.55), rot=0.2, outline=0)
        p.oval(fx * 0.7, -46, 9, 24, lt, outline=0)
        p.oval(fx * 1.35, 24, 28, 21, lt, outline=0)
    elif pet == "cat":
        for x, h in ((-13, 15), (0, 21), (13, 15)):
            p.limb_plain(x + fx * 0.6, -48, x * 0.8 + fx * 0.6, -48 + h + 4, 7, dk)
        p.oval(fx * 1.3, 25, 22, 15, lt, outline=0)
    elif pet == "fox":
        for side in (-1, 1):
            p.oval(side * 37 + fx, 28, 34, 25, lt, rot=side * -0.45, outline=0)
        p.oval(fx * 1.3, 30, 20, 20, lt, outline=0)
    elif pet == "penguin":
        for side in (-1, 1):
            p.oval(side * 18 + fx, 8, 24, 28, lt, outline=0)
        p.oval(fx, 26, 30, 20, lt, outline=0)
    elif pet == "panda":
        for side in (-1, 1):
            p.oval(side * 25 + fx, 4, 16, 20, dk, rot=side * 0.45, outline=0)
    elif pet == "redpanda":
        for side in (-1, 1):
            p.oval(side * 40 + fx, 20, 24, 19, lt, rot=side * -0.5, outline=0)
            p.oval(side * 23 + fx, -20, 9, 6, lt, rot=side * 0.3, outline=0)
            p.oval(side * 33 + fx * 0.9, 27, 7, 15, m, rot=side * 0.35, outline=0)
        p.oval(fx * 1.3, 26, 20, 16, lt, outline=0)
    elif pet == "monkey":
        for side in (-1, 1):
            p.oval(side * 19 + fx, 0, 24, 25, lt, outline=0)
        p.oval(fx * 1.2, 25, 33, 22, lt, outline=0)
    elif pet == "hamster":
        p.oval(fx * 0.7, -44, 11, 20, dk, outline=0)
        for side in (-1, 1):
            p.oval(side * 27 + fx, 26, 29, 23, lt, outline=0)
    elif pet == "owl":
        for side in (-1, 1):
            p.oval(side * 21 + fx, 3, 24, 25, lt, outline=0)
    elif pet == "turtle":
        p.oval(fx, 42, 40, 20, mix_hex(m, lt, 0.55), outline=0)
    elif pet == "frog":
        p.oval(fx, 40, 48, 22, mix_hex(m, lt, 0.7), outline=0)
    c.restore()
    p.glow(-18, -26, 20, 11, "#FFFFFF", 0.35)

    if pet == "frog":
        for side in (-1, 1):
            if pose == "sit":
                p.oval(side * 32 + fx, -32, 14.5, 14.5, WHITE, outline=0, shade=False)
            else:
                p.oval(side * 32 + fx, -31, 17.5, 17.5, mix_hex(m, lt, 0.2), outline=0, shade=False)
        eyes(p, pose, 32, -31, turn, 0.82)
        cheeks(p, 42, 6, turn, 0.8)
        if happy:
            mouth(p, fx, 6, True, 15)
        elif pose == "yawn":
            yawn(p, fx, 16, 1.15)
        else:
            p.curve(fx - 24, 6, fx, 21, fx + 24, 6, 3.8)
        return
    if pet == "turtle":
        eyes(p, pose, 21, -2, turn, 0.95)
        cheeks(p, 33, 14, turn)
        if happy:
            mouth(p, fx * 1.2, 14, True, 9)
        elif pose == "yawn":
            yawn(p, fx * 1.2, 20, 0.9)
        else:
            p.curve(fx * 1.2 - 11, 15, fx * 1.2, 25, fx * 1.2 + 11, 15, 3.6)
        return
    if pet == "owl":
        eyes(p, pose, 21, 2, turn, 1.12)
        cheeks(p, 40, 21, turn, 0.6)
        bx = fx * 1.5
        if pose == "yawn":
            yawn(p, bx, 26, 0.85)
        p.blob([(bx - 7, 11), (bx, 8), (bx + 7, 11), (bx, 25 if happy else 22)], BEAK, outline=3)
        return
    if pet == "penguin":
        eyes(p, pose, 20, 0, turn, 0.88)
        cheeks(p, 33, 16, turn)
        bx = fx * 1.5
        if happy:
            p.blob([(bx - 9, 14), (bx, 26), (bx + 9, 14)], "#E88F22", outline=3)
        elif pose == "yawn":
            yawn(p, bx, 25, 0.85)
        p.blob([(bx - 12, 11), (bx, 6), (bx + 12 + turn * 6, 11), (bx + turn * 5, 19)], BEAK, outline=3)
        return

    if pet == "panda":                            # light eyes, to stand out on the dark patches
        if pose == "sit":
            for side in (-1, 1):
                p.oval(side * 24 + turn * 15 - turn * 4 * (side > 0), 1, 11.5, 14.5, WHITE, outline=0, shade=False)
        line, p.line = p.line, (p.line if pose == "sit" else rgb(WHITE))
        eyes(p, pose, 24, 1, turn, 0.95)
        p.line = line
    else:
        eyes(p, pose, {"cat": 25}.get(pet, 24), 1, turn)
    cheeks(p, 39, 19, turn, 0.85 if pet == "bunny" else 0.6)
    nx = fx * 1.45
    if pet == "dog":
        if pose == "yawn":
            yawn(p, nx, 33)
        else:
            mouth(p, nx, 24, happy, 9)
        p.oval(nx, 16, 9.5, 7, "#4A2D28", outline=0)
        p.oval(nx - 3, 13.5, 3, 1.8, WHITE, outline=0, shade=False)
        for side in (-1, 1):                      # floppy ears go on top
            c.save()
            far = turn * (side > 0)
            c.translate(side * 45 + turn * 2 + far * 8, -26)
            c.scale(1 - far * 0.35, 1 - far * 0.08)
            c.rotate(side * (-0.1 - bounce * 0.22 - (twitch if side < 0 else 0)))
            ear = [(-7, -9), (9, -7), (18, 18), (17, 45), (4, 55), (-9, 42), (-11, 14)]
            p.blob(flip_points(ear, side), dk)
            c.restore()
    elif pet == "monkey":
        if pose == "yawn":
            yawn(p, nx, 32)
        else:
            mouth(p, nx, 24, happy, 8)
        for side in (-1, 1):
            p.oval(nx + side * 4, 16, 2.4, 1.9, "#8A5A4C", rot=side * 0.4, outline=0, shade=False)
    elif pet in ("fox", "panda", "redpanda"):
        if pose in ("yawn", "surprise"):
            yawn(p, nx, 33)
        else:
            mouth(p, nx, 25, happy, 8)
        p.oval(nx, 18, 8, 6, "#3C2224", outline=0)
        p.oval(nx - 2.5, 16, 2.4, 1.5, WHITE, outline=0, shade=False)
    else:
        if pose == "yawn":
            yawn(p, nx, 30)
        else:
            mouth(p, nx, 21, happy, 7)
        p.blob([(nx - 6, 13), (nx + 6, 13), (nx, 20)], "#F2798F", outline=0)
        if pet == "cat":
            for side in (-1, 1):
                for y0, y1 in ((17, 13), (24, 26)):
                    p.curve(side * 42 + fx * 0.6, y0, side * 54, y0 - 1, side * 66 + fx * 0.3, y1, 2.4)


OUTFITS = {"bow": "Bow", "scarf": "Scarf", "flower": "Flower", "shades": "Sunglasses", "party": "Party hat",
           "crown": "Crown", "santa": "Winter hat", "witch": "Witch hat"}


def season(month, day):
    """What pets put on by themselves at this time of year, if anything."""
    if month == 12:
        return "santa"
    if month == 10 and day >= 20:
        return "witch"
    return {1: "scarf", 2: "scarf", 3: "flower", 4: "flower", 5: "shades", 6: "shades", 11: "scarf"}.get(month)


def wear(p, pet, item, turn):
    """Draw an outfit in the head's own space."""
    c = p.c
    top = {"frog": -40, "turtle": -40, "owl": -43, "penguin": -39, "hamster": -43}.get(pet, -45)
    fx = turn * 15
    line = p.line
    c.save()
    if item == "scarf":
        p.line = rgb("#8E2F3E")
        c.translate(turn * -4, -top - 1)
        p.blob([(14, 2), (27, 4), (29, 31), (15, 33)], "#E2596B", outline=3)
        p.blob([(-40, -8), (0, 3), (40, -8), (42, 4), (0, 16), (-42, 4)], "#EF6F7F", outline=3)
    elif item == "shades":
        y = -31 if pet == "frog" else 0
        gap = 32 if pet == "frog" else 24
        p.line = rgb("#1E1B26")
        p.curve(-gap + fx, y - 5, fx, y - 10, gap + fx, y - 5, 5)
        for side in (-1, 1):
            x = side * gap + fx - turn * 4 * (side > 0)
            p.blob([(x - 17, y - 9), (x + 17, y - 9), (x + 15, y + 8), (x, y + 14), (x - 15, y + 8)], "#3A3548", outline=3)
            p.oval(x - 6, y - 4, 5, 2.6, "#A79FC0", rot=-0.5, outline=0, shade=False)
    elif item in ("bow", "flower"):
        if pet == "frog":                    # between the eyes
            c.translate(turn * 11, top + 1)
            c.scale(0.8, 0.8)
        else:
            c.translate(30 + turn * 3, top + 11)
            c.rotate(0.35)
        if item == "bow":
            p.line = rgb("#A23A63")
            for side in (-1, 1):
                p.blob(flip_points([(2, 0), (18, -12), (22, 0), (18, 12)], side), "#FF8FB4", outline=3)
            p.oval(0, 0, 5.5, 6.5, "#FF6F9F", outline=3)
        else:
            p.line = rgb("#B8587F")
            for i in range(5):
                a = i * TAU / 5
                p.oval(math.cos(a) * 9, math.sin(a) * 9, 7.5, 7.5, "#FFC1D8", outline=2.4)
            p.oval(0, 0, 6, 6, "#FFD257", outline=2.4)
    else:
        if pet == "frog":                    # resting on the eyes, not over them
            c.translate(turn * 11, top - 9)
            c.scale(0.86, 0.86)
        else:
            c.translate(turn * 5, top + 7)
        c.rotate(-0.08 + turn * 0.1)
        if item == "santa":
            p.line = rgb("#8A2230")
            p.blob([(-27, 0), (-20, -20), (2, -34), (30, -27), (38, -10), (28, -14), (26, 0)], "#E4485A", outline=3)
            p.line = rgb("#A79CA8")
            p.oval(38, -8, 8, 8, WHITE, outline=3)
            p.blob([(-31, -5), (0, -9), (31, -5), (32, 5), (0, 2), (-32, 5)], WHITE, outline=3)
        elif item == "party":
            p.line = rgb("#3D4E94")
            c.move_to(-19, 0)
            c.curve_to(-8, 5, 8, 5, 19, 0)
            c.line_to(1, -35)
            c.close_path()
            p.finish("#7FA6FF", 3)
            for x, y, col in ((-8, -5, "#FFD257"), (6, -8, "#FF8FB4"), (-1, -19, "#FFFFFF")):
                p.oval(x, y, 3.2, 3.2, col, outline=0, shade=False)
            p.oval(1, -36, 6, 6, "#FFD257", outline=2.6)
        elif item == "crown":
            p.line = rgb("#9A6A10")
            c.move_to(-23, 2)
            for x, y in ((-27, -24), (-12, -12), (0, -30), (12, -12), (27, -24), (23, 2)):
                c.line_to(x, y)
            c.curve_to(10, 6, -10, 6, -23, 2)
            c.close_path()
            p.finish("#FFCF4A", 3)
            for x, col in ((-13, "#6FB7FF"), (0, "#FF6F91"), (13, "#7BD88F")):
                p.oval(x, -4, 3.4, 3.4, col, outline=0, shade=False)
        elif item == "witch":
            p.line = rgb("#2B2140")
            p.blob([(-20, -2), (-10, -24), (6, -36), (13, -30), (11, -20), (20, -2)], "#6A55A0", outline=3)
            p.oval(0, 0, 40, 7, "#6A55A0", outline=3)
            p.limb_plain(-16, -8, 16, -8, 6, "#FFA63D")
    p.line = line
    c.restore()


def mix_hex(a, b, k):
    return "#" + "".join(f"{round(v * 255):02X}" for v in mix(a, b, k))


def _limb_plain(self, x0, y0, x1, y1, width, colour):
    self.c.move_to(x0, y0)
    self.c.line_to(x1, y1)
    self.c.set_line_width(width)
    self.c.set_source_rgb(*rgb(colour))
    self.c.stroke()


Pen.limb_plain = _limb_plain


def tail(p, pet, x, y, side, t, speed):
    """side is 1 for a tail pointing right, -1 for left."""
    k = PETS[pet]
    c = p.c
    wag = math.sin(t * speed) * (0.28 if speed > 4 else 0.1)
    c.save()
    c.translate(x, y)
    c.scale(side, 1)
    c.rotate(wag)
    if pet == "dog":
        p.blob([(-6, 8), (12, 2), (25, -20), (35, -21), (35, -5), (20, 15), (0, 20)], k["main"])
    elif pet == "cat":
        for w, col in ((21, p.line), (13, rgb(k["main"]))):
            c.move_to(-4, 10)
            c.curve_to(32, 14, 36, -14, 24, -28)
            c.curve_to(18, -38, 26, -48, 34, -46)
            c.set_line_width(w)
            c.set_source_rgb(*col)
            c.stroke()
        p.limb_plain(29, -46, 34, -46, 13, k["dark"])
    elif pet == "bunny":
        p.oval(8, 8, 14, 13, WHITE)
    elif pet == "monkey":
        p.limb(-2, 10, 20, -4, 12, k["main"])
    elif pet in ("fox", "redpanda"):
        shape = [(-8, 12), (14, 8), (22, -20), (40, -44), (56, -26), (52, 6), (30, 26), (4, 28)]
        p.blob(shape, k["main"])
        c.save()
        p.blob_path(shape)
        c.clip()
        if pet == "fox":
            p.oval(46, -38, 24, 22, k["light"], rot=0.5, outline=0)
        else:
            p.oval(46, -44, 24, 14, k["dark"], rot=0.5, outline=0)
            for x0, y0, x1, y1 in ((16, -26, 60, -8), (12, -4, 58, 12), (6, 10, 40, 34)):
                p.limb_plain(x0, y0, x1, y1, 7, mix_hex(k["main"], "#FFE2BF", 0.6))
        c.restore()
        p.blob_path(shape)
        c.set_source_rgb(*p.line)
        c.set_line_width(4)
        c.stroke()
    c.restore()


def toy(p, x, y, size=1.0, rot=0.0):
    """The monkey's cuddly toy, a little orange ape with long arms. x, y is the middle of its body."""
    c, line, fur = p.c, p.line, "#D9743C"
    p.line = rgb("#7A3416")
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    c.scale(size, size)
    for side in (-1, 1):
        p.limb(side * 6, 9, side * 12, 20, 8, fur)
        p.limb(side * 9, -5, side * 19, 11, 7.5, fur)
    p.oval(0, 3, 13, 15, fur, outline=3)
    p.blob([(-15, -20), (-11, -34), (0, -39), (11, -34), (15, -20), (8, -9), (-8, -9)], fur, outline=3)
    p.oval(0, -20, 10, 9.5, "#F6CFA4", outline=0)
    for side in (-1, 1):
        p.oval(side * 4, -22, 1.7, 2.1, EYE, outline=0, shade=False)
    p.curve(-3.5, -16.5, 0, -14, 3.5, -16.5, 1.8)
    c.restore()
    p.line = line


def front(p, pet, pose, t):
    k = PETS[pet]
    m, dk, lt = k["main"], k["dark"], k["light"]
    c = p.c
    happy = pose == "happy"
    breath = math.sin(t * 2.2)
    if pet in TAILS:
        tail(p, pet, 132, 158, 1, t, 13.2 if happy else 3.3)
    if pet in BIRDS:
        for x in (80, 120):
            p.oval(x, 185, 17, 7, BEAK)
        lift = 1.25 + math.sin(t * 15.4) * 0.3 if happy else 0.12 + breath * 0.04
        for side in (-1, 1):
            c.save()
            c.translate(100 + side * 41, 122)
            c.rotate(-side * lift)
            p.oval(side * 5, 23, 11, 28, dk, rot=-side * 0.12)
            c.restore()
        p.oval(100, 140, 47 + breath * 0.6, 46, m)
        p.oval(100, 147, 34, 37, lt, outline=0)
        if pet == "owl":
            for x, y in ((86, 138), (100, 138), (114, 138), (93, 150), (107, 150), (100, 162)):
                p.curve(x - 5, y, x, y + 7, x + 5, y, 3, dk)
    elif pet == "frog":
        for side in (-1, 1):
            p.oval(100 + side * 40, 168, 25, 19, dk, rot=side * 0.35)
        p.oval(100, 152, 42 + breath * 0.8, 37, m)
        p.oval(100, 160, 29, 28, lt, outline=0)
        for side in (-1, 1):
            p.oval(100 + side * 27, 185, 17, 7, m)
    else:
        if pet == "turtle":
            p.oval(100, 150, 55, 41, k["shell"])
        elif pet == "panda":
            for side in (-1, 1):
                p.oval(100 + side * 37, 148, 11, 21, dk, rot=side * -0.45)
        p.oval(100, 154, 40 + breath * 0.6, 36, m)
        p.oval(100, 160, 25, 27, lt, outline=0)
        for side in (-1, 1):
            p.oval(100 + side * 20, 183, 16, 9, dk if pet in DARK_PAWS else m if pet == "turtle" else lt)
    if pet == "monkey" and not p.look and not p.lent:        # at work, the toy sits next to the laptop instead
        sway = math.sin(t * 4.4) * 0.12 if happy else 0
        toy(p, 100, 170 + breath * 0.6, 0.86, sway - 0.1)
        for side in (-1, 1):
            p.limb(100 + side * 34, 146, 100 + side * 13, 170 + side * 3 + breath * 0.6, 12, m)
    c.save()
    c.translate(100, {"bunny": 98, "penguin": 80, "owl": 84}.get(pet, 90) + breath * 1.2)
    habit = pose == "habit" and pet
    if habit == "owl":                        # its head goes over to one side, stays a while, then to the other
        c.rotate(0.5 * max(-1, min(1, 1.7 * math.sin(t * 1.1))))
    else:
        c.rotate(math.sin(t * 4.4) * 0.05 if happy else math.sin(t * 1.1) * 0.02)
    head(p, pet, "sit" if pose == "habit" else pose, 0, t)
    chew = math.sin(t * 8.8)
    if habit == "hamster":                    # cheeks full of seeds
        for side in (-1, 1):
            p.oval(side * 45, 24, 21 + chew * 1.2, 19 - chew, lt)
        cheeks(p, 47, 22, 0, 0.8)
    c.restore()
    if habit == "hamster":
        p.blob([(100, 128 + chew), (109, 141 + chew), (107, 154 + chew), (93, 154 + chew), (91, 141 + chew)], "#5A4A52", outline=3)
        for dx in (-4, 0, 4):
            p.limb_plain(100 + dx, 137 + chew, 100 + dx * 1.3, 150 + chew, 1.8, "#F3EADF")
        for side in (-1, 1):
            p.limb(100 + side * 33, 146, 100 + side * 13, 150 + chew, 9, m)
    elif habit == "panda":
        nod = math.sin(t * 4.4) * 3           # each bite pulls the bamboo up a little
        p.limb(142, 176 - nod, 107, 121 - nod, 7, "#8CC65E")
        for k in (0.35, 0.7):
            x, y = 142 - 35 * k, 176 - 55 * k - nod
            p.limb_plain(x - 3.5, y + 2, x + 3.5, y - 2, 2.4, "#4E8A35")
        p.oval(148, 163 - nod, 11, 4.5, "#A5DB74", rot=-0.5, outline=3)
        p.limb(138, 142, 125, 154 - nod, 12, dk)


def slide(p, pet, t):
    """The penguin on its belly, heading right."""
    k = PETS[pet]
    m, dk, lt = k["main"], k["dark"], k["light"]
    kick = math.sin(t * 4.4) * 3
    for y, dy in ((168, kick), (177, -kick)):
        p.oval(30, y + dy, 15, 6.5, BEAK, rot=0.2)
    p.oval(88, 161, 58, 29, m)
    p.c.save()
    p.oval_path(88, 161, 56, 27)
    p.c.clip()
    p.oval(100, 184, 58, 18, lt, outline=0)
    p.c.restore()
    p.oval(70, 147 + kick * 0.5, 29, 10, dk, rot=0.32)
    p.c.save()
    p.c.translate(140, 136)
    p.c.scale(0.9, 0.9)
    head(p, pet, "happy", 1, 0)
    p.c.restore()


def surprise(p, pet, t):
    """The red panda, up on its feet with its paws in the air."""
    k = PETS[pet]
    m, dk, lt = k["main"], k["dark"], k["light"]
    shake = math.sin(t * 13.2) * 2
    tail(p, pet, 128, 164, 1, t, 4.4)
    for side in (-1, 1):
        p.limb(100 + side * 26, 132, 100 + side * 60, 98 + side * shake, 15, dk)
    p.oval(100, 147, 36, 42, m)
    p.oval(100, 152, 23, 31, lt, outline=0)
    for side in (-1, 1):
        p.oval(100 + side * 19, 185, 16, 8, dk)
    p.c.save()
    p.c.translate(100, 72)
    head(p, pet, "surprise", 0, 0)
    p.c.restore()


def shell(p, pet, t):
    """The turtle tucked into its shell, with two eyes looking out."""
    k = PETS[pet]
    for side in (-1, 1):
        p.oval(100 + side * 42, 183, 13, 8, k["main"])
    p.blob([(34, 176), (42, 138), (70, 112), (100, 105), (130, 112), (158, 138), (166, 176), (132, 188), (68, 188)], k["shell"])
    for x, y, r in ((100, 124, 13), (70, 135, 10), (130, 135, 10), (52, 158, 8), (148, 158, 8)):
        p.oval(x, y, r, r * 0.75, mix_hex(k["shell"], "#FFE3B0", 0.45), outline=0)
    p.oval(100, 168, 35, 18, "#33402F")
    shut = math.sin(t * 1.1) > 0.96
    for side in (-1, 1):
        x = 100 + side * 12
        if shut:
            p.curve(x - 6, 167, x, 171, x + 6, 167, 3, WHITE)
        else:
            p.oval(x, 167, 7.5, 9, WHITE, outline=0, shade=False)
            p.oval(x + math.sin(t * 2.2) * 2.5, 168, 4, 5, EYE, outline=0, shade=False)


def nap(p, pet, t):
    """Curled up asleep, with a few Zs drifting off."""
    k = PETS[pet]
    m, dk, lt = k["main"], k["dark"], k["light"]
    c = p.c
    breath = math.sin(t * 1.1)
    if pet in TAILS:
        tail(p, pet, 150, 164, 1, t, 1.1)
    if pet == "turtle":
        p.oval(118, 152, 56, 38 + breath, k["shell"])
    else:
        p.oval(114, 160, 54, 31 + breath * 1.6, dk if pet in BIRDS else m)
    paw = BEAK if pet in BIRDS else dk if pet in DARK_PAWS else m if pet in ("turtle", "frog") else lt
    for x in (112, 142):
        p.oval(x, 185, 15, 7, paw)
    if pet == "monkey":
        toy(p, 153, 166 + breath, 0.95, 0.25)
        p.limb(122, 160 + breath, 150, 172 + breath, 12, m)
    c.save()
    c.translate(78, {"bunny": 150, "penguin": 146, "owl": 148}.get(pet, 146) + breath)
    c.rotate(-0.1)
    c.scale(0.9, 0.9)
    head(p, pet, "blink", 0, 0)
    c.restore()
    for i in range(3):
        rise = (t * 1.1 / TAU + i / 3) % 1
        size, x, y = 6 + rise * 8, 132 + rise * 26 + math.sin(rise * 7) * 4, 104 - rise * 66
        c.set_source_rgba(*p.line, min(1, rise * 5, (1 - rise) * 3))
        c.set_line_width(2.5 + rise * 1.5)
        c.move_to(x - size / 2, y - size / 2)
        for dx, dy in ((1, -1), (-1, 1), (1, 1)):
            c.line_to(x + dx * size / 2, y + dy * size / 2)
        c.stroke()


def commute(p, pet, t):
    """Heading right on two legs: everyone on the way to work, perhaps with a bag, and always the monkey, with its toy."""
    k = PETS[pet]
    m, dk, lt = k["main"], k["dark"], k["light"]
    c = p.c
    a = t * 11
    step = math.sin(a)
    bob = abs(step) * 3
    foot = BEAK if pet in BIRDS else dk if pet in DARK_PAWS else m if pet in ("turtle", "frog") else lt
    arm = dk if pet in (*DARK_PAWS, *BIRDS) else m
    c.translate(100, GROUND)
    c.rotate(step * 0.035)
    c.translate(-100, -GROUND)
    if pet in TAILS:
        tail(p, pet, 66, 158 - bob, -1, t, 11)
    if pet == "turtle":
        p.oval(84, 148 - bob, 40, 38, k["shell"])
    for i, x in enumerate((112, 88)):         # the far foot, then the near one
        swing = math.sin(a + i * math.pi)
        p.oval(x + swing * 9, 184 - max(0, math.cos(a + i * math.pi)) * 7, 16, 8, foot)
    p.oval(99, 147 - bob, 37, 38, m)
    p.oval(108, 152 - bob, 25, 30, lt, outline=0)
    bag = p.look and p.look.bag
    if pet == "monkey":
        toy(p, 129, 160 - bob, 0.92, 0.12 + step * 0.06)
        if bag:                               # the far arm holds on to it
            p.oval(132, 162 - bob, 8, 7, arm)
    c.save()
    c.translate(104, {"bunny": 98, "penguin": 82, "owl": 84}.get(pet, 90) - bob * 1.2)
    c.scale(0.95, 0.95)
    head(p, pet, "sit", 1, 0, bounce=math.sin(a * 2) * 0.4)
    c.restore()
    # The near arm swings a little, and the bag hangs straight down from it.
    x, y = 77 - step * 5, 157 - bob
    if pet == "monkey" and not bag:           # a hug instead
        p.limb(84, 143 - bob, 120, 161 - bob, 12, arm)
        return
    if bag:
        office.bag(p, x, y + 17)
    p.limb(82, 141 - bob, x, y, 11, arm)


def walk(p, pet, t):
    """Heading right. One stride takes a little over half a second."""
    if p.look or pet == "monkey":
        commute(p, pet, t)
        return
    k = PETS[pet]
    m, dk, lt = k["main"], k["dark"], k["light"]
    c = p.c
    a = t * 11
    if pet in BIRDS:
        c.translate(100, GROUND)
        c.rotate(math.sin(a) * 0.085)
        c.translate(-100, -GROUND)
        for i, x in enumerate((86, 116)):
            up = max(0, math.sin(a + i * math.pi)) * 9
            p.oval(x + up * 0.7, 185 - up, 18, 7, BEAK)
        p.oval(98, 140, 45, 46, m)
        p.oval(110, 147, 31, 37, lt, outline=0)
        c.save()
        c.translate(72, 122)
        c.rotate(0.3 + math.sin(a) * 0.3)
        p.oval(0, 22, 11, 28, dk)
        c.restore()
        c.translate(102, 80)
        head(p, pet, "sit", 1, 0)
        return
    if pet in ("bunny", "frog"):
        jump = abs(math.sin(a / 2))
        stretch = math.sin(a) * 0.5
        c.translate(0, -jump * 22)
        c.translate(90, 150)
        c.rotate(-stretch * 0.16)
        c.translate(-90, -150)
        back = dk if pet == "frog" else m
        if pet == "bunny":
            tail(p, pet, 44, 146, -1, 0, 0)
        p.oval(122 + jump * 9, 178, 9, 13, m, rot=-jump * 0.5)
        p.oval(86, 152, 45, 33, m)
        p.oval(96, 164, 30, 19, lt, outline=0)
        p.oval(62 - jump * 8, 184 + jump * 3, 24, 8, back, rot=jump * 0.45)
        p.oval(64, 163, 25, 22, back, rot=-0.2)
        c.translate(126, 106 if pet == "bunny" else 118)
        c.scale(0.9, 0.9)
        head(p, pet, "sit", 1, 0, bounce=jump)
        return
    bob = abs(math.sin(a)) * 4
    swing = math.sin(a) * 13
    legs = ((60, -1), (112, 1))
    paw = dk if pet in DARK_PAWS else m if pet == "turtle" else lt
    for x, s in legs:                     # far legs
        p.limb(x + 12, 160, x + 12 - s * swing, 182 - max(0, -s * math.cos(a)) * 6, 13, dk)
    if pet in TAILS:
        tail(p, pet, 50, 142 - bob, -1, t, 11)
    p.oval(88, 148 - bob, 47, 29, m)
    p.oval(92, 161 - bob, 34, 14, lt, outline=0)
    if pet == "turtle":
        shell = [(34, 156 - bob), (40, 128 - bob), (66, 110 - bob), (98, 112 - bob), (124, 132 - bob), (132, 156 - bob), (84, 163 - bob)]
        p.blob(shell, k["shell"])
        for x, y, r in ((66, 134, 11), (92, 129, 12), (113, 144, 8), (48, 148, 7), (80, 151, 7)):
            p.oval(x, y - bob, r, r * 0.8, mix_hex(k["shell"], "#FFE3B0", 0.45), outline=0)
    for x, s in legs:                     # near legs
        lift = max(0, s * math.cos(a)) * 6
        p.limb(x, 160, x + s * swing, 182 - lift, 15, dk if pet == "panda" else m)
        p.limb_plain(x + s * swing - 1, 183 - lift, x + s * swing + 2, 183 - lift, 14, paw)
    c.translate(126, 98 - bob * 1.3)
    c.scale(0.9, 0.9)
    head(p, pet, "sit", 1, 0, bounce=math.sin(a * 2) * 0.6)


def to_image(surface):
    surface.flush()
    size = (surface.get_width(), surface.get_height())
    return Image.frombuffer("RGBa", size, bytes(surface.get_data()), "raw", "BGRa",
                            surface.get_stride(), 1).convert("RGBA")


def render(pet, size, pose="sit", t=0.0, wear=None, look=None, lent=False):
    """One picture of a pet. lent means the monkey's toy is somewhere else."""
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    c = cairo.Context(surface)
    c.scale(size / UNITS, size / UNITS)
    p = Pen(c, PETS[pet]["line"])
    p.wear, p.look, p.lent = wear, look, lent
    if pet in ("bunny", "fox", "redpanda"):          # tall ears and a long tail need more room
        c.translate(100 + (6 if pose == "walk" else -4), GROUND)
        c.scale(0.9, 0.9)
        c.translate(-100, -GROUND)
    if pose == "walk":
        walk(p, pet, t)
    elif pose == "nap":
        nap(p, pet, t)
    elif pose in ("slide", "surprise", "shell") and pet == {"slide": "penguin", "surprise": "redpanda", "shell": "turtle"}[pose]:
        {"slide": slide, "surprise": surprise, "shell": shell}[pose](p, pet, t)
    else:
        front(p, pet, pose if pose in ("sit", "blink", "happy", "yawn", "habit") else "sit", t)
    return to_image(surface)


def face(pet, size):
    """Just the head, for the settings panel."""
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    c = cairo.Context(surface)
    c.scale(size / 150, size / 150)
    c.translate(75, {"bunny": 98, "frog": 82, "owl": 88}.get(pet, 84))
    c.scale(0.95, 0.95)
    head(Pen(c, PETS[pet]["line"]), pet, "sit", 0, 0)
    return to_image(surface)


CORNER = (28, -27)          # where the badge's dot and close button sit, from its centre


def badge(pet, size, zoom=1.0, close=False, dot=True, look=None):
    """The pet's face in a round bubble, with a small red dot, or a close button instead."""
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    c = cairo.Context(surface)
    c.scale(size / 100, size / 100)
    c.translate(50, 50)
    c.scale(zoom, zoom)
    k = PETS[pet]
    p = Pen(c, k["line"])
    p.look = look
    p.glow(0, 5, 47, 45, "#28193A", 0.55)
    p.oval(0, 0, 38, 38, mix_hex(k["main"], "#FFFFFF", 0.78), outline=3.2)
    c.save()
    p.oval_path(0, 0, 36.5, 36.5)
    c.clip()
    c.translate(0, {"bunny": 13, "frog": 5}.get(pet, 6))
    c.scale(0.5, 0.5)
    head(p, pet, "sit", 0, 0)
    c.restore()
    if not dot:
        return to_image(surface)
    x, y = CORNER
    r = 15 if close else 9
    p.oval(x, y, r, r, "#33293D" if close else "#FF5D73", outline=0, shade=not close)
    p.oval_path(x, y, r, r)
    c.set_source_rgb(1, 1, 1)
    c.set_line_width(2.6)
    c.stroke()
    if close:
        for d in (-1, 1):
            c.move_to(x - 5, y - 5 * d)
            c.line_to(x + 5, y + 5 * d)
        c.set_line_width(3.6)
        c.stroke()
    return to_image(surface)


def ball(size, spin=0.0):
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    c = cairo.Context(surface)
    c.scale(size / 40, size / 40)
    c.translate(20, 20)
    c.rotate(spin)
    p = Pen(c, "#8A2A2A")
    p.oval(0, 0, 17, 17, "#FF6B5E", outline=0)
    c.save()
    p.oval_path(0, 0, 17, 17)
    c.clip()
    p.curve(-20, -4, 0, 9, 20, -4, 6, WHITE)
    c.restore()
    p.oval_path(0, 0, 17, 17)
    c.set_source_rgb(*p.line)
    c.set_line_width(3)
    c.stroke()
    c.rotate(-spin)
    p.oval(-6, -8, 4, 2.6, WHITE, rot=-0.5, outline=0, shade=False)
    return to_image(surface)


def basketball(size, spin=0.0):
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    c = cairo.Context(surface)
    c.scale(size / 40, size / 40)
    c.translate(20, 20)
    p = Pen(c, "#6B3214")
    p.oval(0, 0, 17, 17, "#F58B3C", outline=0)
    c.save()
    p.oval_path(0, 0, 17, 17)
    c.clip()
    c.rotate(spin)
    p.curve(-20, 0, 0, 0, 20, 0, 2)
    p.curve(0, -20, 0, 0, 0, 20, 2)
    p.curve(-13, -20, -1, 0, -13, 20, 2)
    p.curve(13, -20, 1, 0, 13, 20, 2)
    c.restore()
    p.oval_path(0, 0, 17, 17)
    c.set_source_rgb(*p.line)
    c.set_line_width(2.8)
    c.stroke()
    p.oval(-6, -9, 4, 2.4, "#FFD3AE", rot=-0.5, outline=0, shade=False)
    return to_image(surface)


# The hoop's own 130x190 space: it hangs on the right, with the rim reaching left.
HOOP = dict(w=130, h=190, rim_y=88, rim_left=20, rim_right=100, board=104, board_top=8, board_bottom=108)


def hoop(scale, sway=0.0):
    h = HOOP
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, h["w"] * scale, h["h"] * scale)
    c = cairo.Context(surface)
    c.scale(scale, scale)
    p = Pen(c, "#4A5063")
    c.rectangle(114, 58, 20, 12)
    p.finish("#9AA3B8", 3)
    c.rectangle(h["board"], h["board_top"], 11, h["board_bottom"] - h["board_top"])
    p.finish("#FDFDFF", 3)
    left, right, y = h["rim_left"], h["rim_right"], h["rim_y"]
    # The net: crossing strands that narrow towards the bottom, and swing when scored on
    c.set_line_width(2.2)
    for colour, wide in (((0.55, 0.58, 0.68), 3.4), ((1, 1, 1), 1.8)):
        c.set_source_rgb(*colour)
        c.set_line_width(wide)
        n = 6
        for lean in (1, -1):
            for i in range(n + 1):
                j = min(max(i + lean * 2, 0), n)
                x0 = left + 4 + (right - left - 8) * i / n
                x1 = left + 20 + (right - left - 40) * j / n + sway * 9
                c.move_to(x0, y)
                c.curve_to(x0, y + 22, x1, y + 34, x1, y + 56)
                c.stroke()
    p.line = rgb("#8E2B1C")
    c.move_to(left, y)
    c.line_to(h["board"], y)
    for wide, colour in ((9, p.line), (5, rgb("#F2603E"))):
        c.set_line_width(wide)
        c.set_source_rgb(*colour)
        c.stroke_preserve()
    c.new_path()
    return to_image(surface)


CUPS = (45, 130, 215)      # where the three cups stand, in units of a picture 260 wide and 200 tall


def cups(w, h, places, lifts, toy_at=None):
    """Three cups. places holds (x, depth) for each, lifts how far each is up, and toy_at where the toy shows."""
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    c = cairo.Context(surface)
    c.scale(h / 200, h / 200)
    p = Pen(c, "#7A2F3E")
    if toy_at is not None:
        toy(p, toy_at, 165, 0.92)
    for i in sorted(range(3), key=lambda i: places[i][1]):      # the ones further back first
        x, depth = places[i]
        c.save()
        c.translate(x, 192 + depth * 5 - lifts[i] * 86)
        c.scale(1 + depth * 0.07, 1 + depth * 0.07)
        c.move_to(-33, 0)
        c.line_to(-24, -72)
        c.curve_to(-22, -80, 22, -80, 24, -72)
        c.line_to(33, 0)
        c.curve_to(20, 5, -20, 5, -33, 0)
        c.close_path()
        shape = c.copy_path()
        p.finish("#EF6F7F", 0)
        c.save()
        c.append_path(shape)
        c.clip()
        p.limb_plain(-40, -24, 40, -24, 11, "#FFE9D6")
        c.restore()
        c.append_path(shape)
        c.set_source_rgb(*p.line)
        c.set_line_width(4)
        c.stroke()
        p.glow(-12, -54, 8, 15, WHITE, 0.45)
        c.restore()
    return to_image(surface)


def flies(w, h, scale, spots, tongue, t):
    """The frog's snack time: flies at the given spots, and its tongue from one point to another."""
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    c = cairo.Context(surface)
    c.scale(scale, scale)
    p = Pen(c, "#3B3447")
    if tongue:
        x0, y0, x1, y1 = (v / scale for v in tongue)
        p.line = rgb("#A8324A")
        p.limb(x0, y0, x1, y1, 7, "#FF7C93")
        p.oval(x1, y1, 8, 7, "#FF7C93", outline=3)
        p.line = rgb("#3B3447")
    for i, (x, y) in enumerate(spots):
        c.save()
        c.translate(x / scale, y / scale)
        c.scale(1.15, 1.15)
        flap = math.sin(t * 60 + i * 2)
        for side in (-1, 1):
            p.oval(side * 8, -8 - flap * 2, 8, 5, "#DDF1FB", rot=side * (-0.6 - flap * 0.35), outline=2)
        p.oval(0, 0, 9, 7.5, "#6B6480", outline=2.6)
        for side in (-1, 1):
            p.oval(side * 4, -3, 3.4, 3.8, WHITE, outline=0, shade=False)
            p.oval(side * 3.6, -2.6, 1.7, 2, EYE, outline=0, shade=False)
        c.restore()
    return to_image(surface)


def wool(size, spin=0.0):
    """The cat's ball of yarn."""
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    c = cairo.Context(surface)
    c.scale(size / 40, size / 40)
    p = Pen(c, "#93304F")
    p.oval(20, 20, 17, 17, "#F07F9E", outline=3)
    c.translate(20, 20)
    c.rotate(spin)
    for d in (-9, -1, 7):
        p.curve(-13, d, 0, d - 8, 13, d + 2, 2.2, "#B84A6C")
    p.curve(-6, 13, 4, 4, 2, -14, 2.2, "#B84A6C")
    return to_image(surface)


def board(w, h, scale):
    """An empty see-through picture for a game, with a pen to draw on it."""
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    c = cairo.Context(surface)
    c.scale(scale, scale)
    return surface, c, Pen(c, "#3B3447")


def carrots(w, h, scale, spots):
    """Falling carrots, as (x, y, turn)."""
    surface, c, p = board(w, h, scale)
    p.line = rgb("#A3521B")
    for x, y, turn in spots:
        c.save()
        c.translate(x / scale, y / scale)
        c.rotate(turn)
        c.scale(1.2, 1.2)
        for dx in (-5, 0, 5):
            p.limb_plain(dx * 0.4, -11, dx, -22, 4, "#5DAE55")
        p.blob([(-8, -11), (0, -14), (8, -11), (5, 6), (0, 17), (-5, 6)], "#FF9A45", 3)
        for y0, x0 in ((-5, -5), (2, 1)):
            p.limb_plain(x0, y0, x0 + 4, y0, 1.8, "#D8752A")
        c.restore()
    return to_image(surface)


def ice(w, h, scale, target=None, arrow=None):
    """A strip of ice with a target on it, or just the arrow that shows where a slide would end."""
    surface, c, p = board(w, h, scale)
    wide, floor = w / scale, h / scale
    if target is not None:
        p.line = rgb("#7FB4D3")
        p.oval(wide / 2, floor - 9, wide / 2 - 4, 8, "#CDEBFA", outline=2.5)
        for rx, colour in ((36, "#E2596B"), (24, "#FFFFFF"), (11, "#E2596B")):
            p.oval(target / scale, floor - 9, rx, rx * 0.17, colour, outline=0, shade=False)
    if arrow is not None:
        x, y = arrow / scale, floor - 24
        p.line = rgb("#33293D")
        c.move_to(x, y)
        for dx, dy in ((-14, -18), (-6, -18), (-6, -36), (6, -36), (6, -18), (14, -18)):
            c.line_to(x + dx, y + dy)
        c.close_path()
        p.finish("#FFC24B", 3)
    return to_image(surface)


STALK = 23                  # how tall one piece of the panda's tower is


def tower(w, h, scale, pieces, loose=None):
    """A stack of bamboo, from the ground up. Pieces are (middle, width), and a loose one also has a height."""
    surface, c, p = board(w, h, scale)
    p.line = rgb("#3F7A2C")
    floor = h / scale - 4
    for x, wide, y in [(x, wide, floor - (i + 1) * STALK) for i, (x, wide) in enumerate(pieces)] + ([loose] if loose else []):
        office.box(p, x - wide / 2, y, wide, STALK - 2, min(7, wide / 2), "#8CC65E", 3)
        for k in (0.3, 0.7):
            if wide > 26:
                p.limb_plain(x + (k - 0.5) * wide, y + 3, x + (k - 0.5) * wide, y + STALK - 5, 2.6, "#5C9C40")
    return to_image(surface)


def track(w, h, scale, snail, finish, beat):
    """The race: a snail, the finish flag, and a ring that closes on a dot with every beat (from 0 to 1)."""
    surface, c, p = board(w, h, scale)
    wide, floor = w / scale, h / scale
    x = finish / scale
    p.limb(x, floor - 4, x, floor - 74, 3, "#D9CFE1")
    for i in range(4):
        for j in range(3):
            c.rectangle(x + 2 + i * 10, floor - 76 + j * 10, 10, 10)
            c.set_source_rgb(*rgb("#33293D" if (i + j) % 2 else WHITE))
            c.fill()
    c.rectangle(x + 2, floor - 76, 40, 30)
    c.set_source_rgb(*p.line)
    c.set_line_width(2.4)
    c.stroke()
    x, y = snail / scale, floor - 5
    p.line = rgb("#6B4A32")
    p.blob([(x - 30, y), (x - 6, y - 9), (x + 14, y - 12), (x + 20, y - 27), (x + 31, y - 26), (x + 31, y - 6), (x + 22, y + 1)], "#F1CFA5", 3)
    p.oval(x - 5, y - 20, 17, 16, "#E88A6A", outline=3)
    p.curve(x - 14, y - 18, x - 5, y - 36, x + 3, y - 19, 2.6)
    p.curve(x + 3, y - 19, x - 4, y - 8, x - 7, y - 19, 2.6)
    for dx in (22, 30):
        p.limb_plain(x + dx, y - 26, x + dx + 2, y - 37, 2.6, "#6B4A32")
        p.oval(x + dx + 2, y - 38, 3.4, 3.4, EYE, outline=0, shade=False)
    x, y = wide / 2, 34
    near = beat > 0.82 or beat < 0.18
    p.line = rgb("#33293D")
    p.oval(x, y, 11, 11, "#5BC8AF" if near else "#FFFFFF", outline=3, shade=False)
    p.oval_path(x, y, 12 + 18 * (1 - beat), 12 + 18 * (1 - beat))
    c.set_source_rgba(*p.line, 0.35 + 0.6 * beat)
    c.set_line_width(3)
    c.stroke()
    return to_image(surface)


def heart(size):
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    c = cairo.Context(surface)
    c.scale(size / 40, size / 40)
    c.move_to(20, 35)
    c.curve_to(-6, 16, 8, -2, 20, 11)
    c.curve_to(32, -2, 46, 16, 20, 35)
    c.close_path()
    p = Pen(c, "#C2375A")
    p.finish("#FF6F91", 2.6)
    p.oval(13, 13, 3.4, 2.4, WHITE, rot=-0.6, outline=0, shade=False)
    return to_image(surface)


CONFETTI = 4.0              # seconds from the popper turning up until the last piece is gone
POP = 0.35                  # when it goes off
PARTY = (3.4, 2)            # how wide and tall the picture is, in pets


def popper(p, t):
    """A party popper, aimed at the pet. It swells before it goes off, then kicks back."""
    c = p.c
    size = min(1, t / 0.15) * min(1, max(0, (CONFETTI - 0.6 - t) / 0.3))
    if size <= 0:
        return
    squeeze = 1 + 0.16 * math.sin(min(1, t / POP) * math.pi) if t < POP else 1 - 0.3 * math.exp(-(t - POP) * 9)
    c.save()
    c.translate(148, 268)
    c.rotate(0.42)
    c.scale(size / squeeze, size * squeeze)
    cone = [(-4, 2), (-17, -42), (17, -42), (4, 2)]
    c.move_to(*cone[0])
    for x, y in cone[1:]:
        c.line_to(x, y)
    c.close_path()
    shape = c.copy_path()
    c.set_source_rgb(*rgb("#5B8DEF"))
    c.fill()
    c.save()
    c.append_path(shape)
    c.clip()
    for y in (-8, -24, -40):
        p.limb_plain(-22, y + 5, 22, y - 5, 6, "#FFC24B")
    c.restore()
    c.append_path(shape)
    c.set_line_width(3.4)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.set_source_rgb(*p.line)
    c.stroke()
    p.oval(0, -42, 17, 5, "#FFE9B8" if t < POP else "#33293D", outline=3)
    c.restore()


def confetti(w, h, t):
    """One frame of a party popper going off once: up in a burst, then fluttering to the ground."""
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    c = cairo.Context(surface)
    c.scale(h / 280, h / 280)
    rnd, since = random.Random(7), t - POP
    for i in range(70):
        # Fast at first, then the air slows it down until it only drifts.
        aim, push, drift, spin = rnd.gauss(0.42, 0.3), rnd.uniform(360, 880), rnd.uniform(100, 150), rnd.uniform(-7, 7)
        turn, sway = rnd.random() * TAU, rnd.random() * TAU
        if since <= 0:
            continue
        gone = (1 - math.exp(-3 * since)) / 3
        x = 166 + math.sin(aim) * push * gone + math.sin(since * 5 + sway) * 5 * min(1, since)
        y = 228 + drift * since - (math.cos(aim) * push + drift) * gone
        seen = min(1, (276 - y) / 14, (CONFETTI - t) / 0.5)          # it fades as it lands
        if seen <= 0:
            continue
        c.save()
        c.translate(x, y)
        c.rotate(turn + spin * gone * 3)
        c.scale(1, 0.35 + 0.65 * abs(math.cos(since * 6 + sway)))
        c.rectangle(-4, -2.7, 8, 5.4)
        c.set_source_rgba(*rgb(("#FF6F91", "#FFC24B", "#5BC8AF", "#5B8DEF", "#A66BD4")[i % 5]), seen)
        c.fill()
        c.restore()
    popper(Pen(c, "#33293D"), t)
    return to_image(surface)


import office  # noqa: E402  (last, because it draws with the tools above)
