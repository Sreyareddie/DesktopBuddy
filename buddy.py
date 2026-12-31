#!/usr/bin/env python3
"""Desktop Buddy: a different cartoon pet drops by with news, facts and tiny breaks.

Run it:              python3 buddy.py
Call a pet over:     run it again while it's already running
Try one thing:       python3 buddy.py --kind riddle
"""
import argparse
import ctypes
import json
import math
import os
import random
import subprocess
import sys
import time
from datetime import date, datetime, timedelta
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
SETTINGS = os.path.join(HERE, "settings.json")
PROGRESS = os.path.join(HERE, "progress.json")  # hearts, breaks and puzzles
SAVED = os.path.join(HERE, "saved.json")       # things you starred
HISTORY = os.path.join(HERE, "history.json")   # what you've already seen
SOUNDS = os.path.join(HERE, "sounds")
FOUND = os.path.join(HERE, "found.json")       # what was collected online
LESSONS = os.path.join(HERE, "lessons.json")   # how far you are with your learning topics
QUESTIONS = os.path.join(HERE, "questions.json")   # your own questions about them

# Wayland doesn't let apps place their own windows, so run through XWayland.
# Work in real pixels (GDK_SCALE=1) and scale ourselves, which keeps the art sharp.
os.environ["GDK_BACKEND"] = "x11"
if "BUDDY_SCALE" not in os.environ:
    env = {k: v for k, v in os.environ.items() if k != "GDK_SCALE"}
    probe = ("import gi;gi.require_version('Gdk','3.0');from gi.repository import Gdk;"
             "d=Gdk.Display.get_default();print((d.get_primary_monitor() or d.get_monitor(0)).get_scale_factor())")
    try:
        found = subprocess.run([sys.executable, "-c", probe], env=env, capture_output=True,
                               text=True, timeout=15).stdout.strip()
    except subprocess.TimeoutExpired:
        found = ""
    os.environ["BUDDY_SCALE"] = found if found.isdigit() else "1"
os.environ["GDK_SCALE"] = "1"
S = int(os.environ["BUDDY_SCALE"])

import cairo  # noqa: E402
import gi  # noqa: E402
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk, Pango  # noqa: E402

import content as C  # noqa: E402
import lessons  # noqa: E402
import office  # noqa: E402
import pets as P  # noqa: E402
import puzzles  # noqa: E402
import sounds  # noqa: E402

SIZE = 136 * S             # how big a pet is on screen
FOOT = SIZE * (P.UNITS - P.GROUND) / P.UNITS
FPS = 30
WORK_KINDS = C.GROUPS["Read"][1] + C.GROUPS["Rest"][1]      # what pets bring during work hours
WORK_GAP, WORK_ITEMS = 60, 2      # minutes between visits, and things per visit, at the most often
NEXT, BYE = "next", "bye"
EARLY = 5                  # the hour a new day starts, for a brief "at login"
WEEK_DAY, WEEK_HOUR = 4, 15       # the week in AI comes on Fridays from 3 pm
STREAKS = (3, 5, 7, 10, 14, 21, 30, 50, 75, 100, 150, 200, 250, 300, 365)    # days in a row worth a little party
LEVELS = ((5, "Friend"), (15, "Good friend"), (30, "Best friend"))      # hearts with one pet
DAILY_HEARTS = 5           # how much a friendship can grow in a day
GIFT = 0.25                # how often a best friend brings a gift
TRICKS = {**dict.fromkeys(("dog", "cat", "fox", "frog", "monkey"), "flip"), **dict.fromkeys(("bunny", "penguin", "redpanda", "owl"), "spin"),
          **dict.fromkeys(("panda", "hamster", "turtle"), "roll")}
TOGETHER = 0.15            # how often a second pet comes along
ENTRANCES = {"dog": "fetch_in", "fox": "peek_in", "penguin": "slide_in", "bunny": "leap_in", "frog": "leap_in"}
STARTLED = 1.5             # seconds the red panda and the turtle need to get over it
NAP_AFTER = 20             # seconds without a click until the cat dozes off
FACTS = ("dyk", "science", "animal", "word", "today")      # what the owl likes best
BALL = 40 * S
GRAVITY = 1700 * S
# Hearts needed to unlock each outfit
UNLOCKS = {"bow": 5, "scarf": 15, "flower": 30, "shades": 50, "party": 80, "crown": 120}
PAD = 14 * S               # room around a card for its shadow
INK, SOFT = "#33293D", "#776C82"


def tint(colour, k):
    return P.mix_hex(colour, "#FFFFFF", k)


def make_css():
    css = f"""
window {{ background: transparent; }}
.card {{ background: #FFFFFF; border: {2.5*S}px solid {INK}; border-radius: {20*S}px;
  padding: {13*S}px {16*S}px {15*S}px; margin: {PAD}px; box-shadow: 0 {4*S}px {10*S}px rgba(40,25,55,0.28); }}
.card label {{ color: {INK}; font-family: "Ubuntu Sans", "Ubuntu", sans-serif; font-size: {15*S}px; }}
.card label.who {{ color: {SOFT}; font-size: {12*S}px; }}
.card label.head {{ font-size: {21*S}px; font-weight: 800; }}
.card label.note {{ color: {SOFT}; font-size: {13*S}px; }}
.card label.emoji {{ font-size: {38*S}px; }}
.card label.big {{ font-size: {26*S}px; font-weight: 800; }}
.card label.count {{ font-size: {40*S}px; font-weight: 800; }}
.card label.chip {{ color: #FFFFFF; font-size: {12*S}px; font-weight: bold; border-radius: {11*S}px; padding: {3*S}px {10*S}px; }}
.card button {{ background: #F3EFF6; border: none; border-radius: {14*S}px; padding: {7*S}px {14*S}px;
  box-shadow: none; text-shadow: none; -gtk-icon-shadow: none; min-height: 0; min-width: 0; outline: none;
  transition: background 120ms; }}
.card button label {{ font-weight: bold; font-size: {14*S}px; }}
.card button label.note {{ font-weight: normal; font-size: {12*S}px; }}
.tag {{ background: {INK}; color: #FFFFFF; font-family: "Ubuntu Sans", "Ubuntu", sans-serif; font-size: {13*S}px; font-weight: bold;
  border-radius: {13*S}px; padding: {5*S}px {12*S}px; margin-right: {4*S}px; }}
.card button:hover {{ background: #E6DFEC; }}
.card button:active {{ background: #D9CFE1; }}
.card button.round {{ padding: 0; border-radius: {12*S}px; min-width: {24*S}px; min-height: {24*S}px; background: transparent; }}
.card button.round:hover {{ background: #F0EAF4; }}
.card button.round label {{ font-size: {16*S}px; color: {SOFT}; }}
.card button.right, .card button.right:disabled {{ background: #CFEFD9; }}
.card button.wrong, .card button.wrong:disabled {{ background: #FBD8D6; }}
.card button:disabled label {{ color: {INK}; }}
.card button.tile {{ min-width: {54*S}px; min-height: {54*S}px; padding: 0; border-radius: {14*S}px; background: #F6E3D5; }}
.card button.tile:hover {{ background: #F0D3BE; }}
.card button.tile label {{ font-size: {26*S}px; }}
.card button.tile.open {{ background: #FFFFFF; box-shadow: inset 0 0 0 {2*S}px #EBC7AE; }}
.card button.tile.done {{ background: #CFEFD9; }}
.card button.tile.big {{ min-width: {88*S}px; min-height: {70*S}px; opacity: 0.5; }}
.card button.tile.big label {{ color: #FFFFFF; }}
.card button.tile.big.lit {{ opacity: 1; box-shadow: 0 0 0 {4*S}px {INK}; }}
.card button.tile.red, .card button.tile.red:hover {{ background: #E2596B; }}
.card button.tile.blue, .card button.tile.blue:hover {{ background: #4A84DC; }}
.card button.tile.green, .card button.tile.green:hover {{ background: #2FA36B; }}
.card button.tile.gold, .card button.tile.gold:hover {{ background: #DE9A1B; }}
.card label.title {{ font-weight: bold; }}
.card .settings {{ background: #FAF8FC; border-radius: {16*S}px; padding: {2*S}px {14*S}px; }}
.card .setting {{ padding: {8*S}px 0; border-top: {S}px solid #ECE7F0; }}
.card .setting.first {{ border-top-width: 0; }}
.card .stepper {{ background: #FFFFFF; border: {S}px solid #E3DCE9; border-radius: {14*S}px; padding: {2*S}px; }}
.card .stepper label {{ font-size: {14*S}px; }}
.card button.time {{ background: transparent; border-radius: {11*S}px; padding: {4*S}px {12*S}px; }}
.card button.time:hover {{ background: #F0EAF4; }}
.card button.time.on {{ background: {INK}; }}
.card button.time.on label {{ color: #FFFFFF; }}
.card button.kind {{ background: #FFFFFF; border: {S}px solid #E3DCE9; padding: {5*S}px {6*S}px; border-radius: {12*S}px; }}
.card button.kind:hover {{ background: #F5F1F8; }}
.card button.kind label {{ font-size: {13*S}px; font-weight: normal; color: #8A8094; }}
.card button.kind.on label {{ font-weight: bold; color: {INK}; }}
.card button.plain {{ background: transparent; }}
.card button.plain:hover {{ background: #FBE4E2; }}
.card button.switch {{ background: transparent; padding: {4*S}px {6*S}px; border-radius: {10*S}px; }}
.card button.switch:hover {{ background: #F5F1F8; }}
.card button.switch label {{ font-weight: normal; }}
.card button.star label {{ font-size: {18*S}px; }}
.card button.star.on label {{ color: #E8A100; }}
.library label {{ color: {INK}; font-family: "Ubuntu Sans", "Ubuntu", sans-serif; font-size: {15*S}px; }}
.library label.head {{ font-size: {21*S}px; font-weight: 800; }}
.library label.note {{ color: {SOFT}; font-size: {13*S}px; }}
.library button {{ background: #F3EFF6; border: none; border-radius: {14*S}px; padding: {7*S}px {14*S}px; box-shadow: none;
  text-shadow: none; min-height: 0; min-width: 0; }}
.library button label {{ font-weight: bold; font-size: {14*S}px; }}
.library button:hover {{ background: #E6DFEC; }}
.library button.tab {{ padding: {10*S}px {8*S}px; }}
.library button.tab.on, .library button.main {{ background: {INK}; }}
.library button.tab.on label, .library button.main label {{ color: #FFFFFF; }}
.library button.friend {{ background: #FAF8FC; padding: {5*S}px {8*S}px; }}
.library button.friend:hover {{ background: #EFE9F4; }}
.library button.friend label.note {{ font-weight: normal; font-size: {12*S}px; }}
.library label.gifts {{ font-size: {26*S}px; }}
.library button:focus {{ box-shadow: 0 0 0 {2*S}px #8FB3EA; }}
.library label.chip {{ color: #FFFFFF; font-size: {12*S}px; font-weight: bold; border-radius: {11*S}px; padding: {3*S}px {10*S}px; }}
.library button:disabled {{ background: #FAF8FC; }}
.library button:disabled label {{ color: #8A8094; font-weight: normal; }}
.library .row {{ background: #FAF8FC; border-radius: {14*S}px; padding: {12*S}px {14*S}px; }}
.library entry {{ background: #FFFFFF; color: {INK}; border: {2*S}px solid #D9CFE1; border-radius: {14*S}px;
  padding: {7*S}px {12*S}px; font-size: {15*S}px; box-shadow: none; min-height: 0; caret-color: {INK}; }}
.library entry:focus {{ border-color: #3F73C4; }}
.library scrolledwindow, .library viewport {{ background: transparent; border: none; }}
.card .track {{ background: #ECE7F0; border-radius: {4*S}px; min-height: {8*S}px; }}
.card .bar {{ border-radius: {4*S}px; min-height: {8*S}px; }}
"""
    for i, (colour, _) in enumerate(C.GROUPS.values()):
        css += f"""
.card .chip.g{i}, .library .chip.g{i} {{ background: {colour}; }}
.card .bar.g{i} {{ background: {colour}; }}
.card button.go.g{i} {{ background: {colour}; }}
.card button.go.g{i} label {{ color: #FFFFFF; }}
.card button.go.g{i}:hover {{ background: {P.mix_hex(colour, "#000000", 0.14)}; }}
.card button.pick.g{i} {{ background: {tint(colour, 0.86)}; }}
.card button.kind.on.g{i} {{ background: {tint(colour, 0.84)}; border-color: {tint(colour, 0.45)}; }}
.card button.kind.on.g{i}:hover {{ background: {tint(colour, 0.74)}; }}
.card button.pick.g{i}:hover {{ background: {tint(colour, 0.7)}; }}
"""
    for pet, k in P.PETS.items():
        css += f".card.{pet} {{ border-color: {k['line']}; }}\n"
    return css


SPECIAL = {"day": "Special day", "gift": "A gift"}      # bubbles that aren't activities


def group_class(kind):
    if kind in SPECIAL:
        return "g1"
    return next(f"g{i}" for i, (_, kinds) in enumerate(C.GROUPS.values()) if kind in kinds)


def to_pixbuf(im):
    return GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes.new(im.tobytes()), GdkPixbuf.Colorspace.RGB,
                                           True, 8, im.width, im.height, im.width * 4)


def picture(w, h, paint):
    """Draw a small image with cairo and wrap it in a widget."""
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, round(w * S), round(h * S))
    c = cairo.Context(surface)
    c.scale(S, S)
    paint(c)
    return Gtk.Image.new_from_pixbuf(to_pixbuf(P.to_image(surface)))


def tail_picture(line):
    def paint(c):
        c.move_to(3, 0)
        c.curve_to(9, 5, 10, 13, 13, 18)
        c.curve_to(19, 14, 25, 8, 27, 0)
        c.set_source_rgb(1, 1, 1)
        c.fill_preserve()
        c.set_source_rgb(*P.rgb(line))
        c.set_line_width(2.5)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.stroke()
        c.rectangle(4.9, 0, 20.4, 3.2)       # open the seam into the card
        c.set_source_rgb(1, 1, 1)
        c.fill()
    return picture(30, 21, paint)


def switch_picture(on, colour):
    def paint(c):
        c.arc(10, 10, 9, math.pi / 2, math.pi * 1.5)
        c.arc(24, 10, 9, -math.pi / 2, math.pi / 2)
        c.close_path()
        c.set_source_rgb(*P.rgb(colour if on else "#CFC7D6"))
        c.fill()
        c.arc(24 if on else 10, 10, 6.6, 0, math.tau)
        c.set_source_rgb(1, 1, 1)
        c.fill()
    return picture(34, 20, paint)


def styled(widget, *classes):
    for name in classes:
        if name:
            widget.get_style_context().add_class(name)
    return widget


def make_label(text, *classes, width=36):
    lab = Gtk.Label(xalign=0)
    lab.set_text(text)
    lab.set_line_wrap(True)
    lab.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
    lab.set_max_width_chars(width)
    return styled(lab, *classes)


def make_button(text, action, *classes, left=False):
    b = Gtk.Button()
    lab = Gtk.Label(label=text, xalign=0 if left else 0.5)
    b.add(lab)
    b.set_can_focus(False)
    b.connect("clicked", lambda _b: action())
    return styled(b, *classes)


def open_link(url):
    try:
        Gio.AppInfo.launch_default_for_uri(url, None)
    except GLib.Error as e:
        print("couldn't open the link:", e.message)


class Popup(Gtk.Window):
    """A borderless, see-through window that floats on top and never takes focus."""

    def __init__(self):
        super().__init__(type=Gtk.WindowType.POPUP)
        self.set_visual(self.get_screen().get_rgba_visual())
        self.set_app_paintable(True)
        self.set_accept_focus(False)
        self.set_resizable(False)


def ignore_clicks(window):
    """Let clicks fall through a window to whatever is under it, by giving it no clickable area."""
    try:
        x, ext = ctypes.CDLL("libX11.so.6"), ctypes.CDLL("libXext.so.6")
    except OSError:
        return
    x.XOpenDisplay.restype = ctypes.c_void_p
    x.XCloseDisplay.argtypes = [ctypes.c_void_p]
    ext.XShapeCombineRectangles.argtypes = [ctypes.c_void_p, ctypes.c_ulong, *[ctypes.c_int] * 3, ctypes.c_void_p, *[ctypes.c_int] * 3]
    window.get_display().sync()              # the X server must know the window first
    display = x.XOpenDisplay(None)
    if display:
        ext.XShapeCombineRectangles(display, window.get_window().get_xid(), 2, 0, 0, None, 0, 0, 0)     # 2: input, 0: replace
        x.XCloseDisplay(display)


class Sprite(Popup):
    """A window showing one picture, cropped where it passes the screen edges."""

    def __init__(self, area):
        super().__init__()
        self.area, self.shape, self.spot = area, None, None
        self.pic = Gtk.Image()
        self.add(self.pic)

    def clear(self):
        self.hide()
        self.shape = self.spot = None
        if self.get_window():
            self.get_window().set_cursor(None)

    def paint(self, pic, x, y):
        """Show a pixbuf with its top-left corner at x, y."""
        x, y = round(x), round(y)
        w, h = pic.get_width(), pic.get_height()
        ax, _, aw, _ = self.area
        left, right = max(0, ax - x), max(0, x + w - ax - aw)
        if left + right >= w:
            self.clear()
            return
        if left or right:
            w -= left + right
            pic = pic.new_subpixbuf(left, 0, w, h)
            x += left
        if pic is not self.pic.get_pixbuf():
            self.pic.set_from_pixbuf(pic)
        if (w, h) != self.shape:
            self.resize(w, h)
            self.shape = (w, h)
        if (x, y) != self.spot:
            self.move(x, y)
            self.spot = (x, y)
        if not self.get_visible():
            self.show_all()


class Progress:
    """Hearts earned together, friendships with each pet, breaks taken and puzzles solved."""

    def __init__(self, path):
        self.path, self.hearts, self.solved, self.breaks = path, 0, 0, {}
        self.friends, self.grown, self.gifts, self.gift_day = {}, ("", {}), {}, ""       # grown: a day, and hearts by pet that day
        try:
            with open(path) as f:
                d = json.load(f)
            self.hearts, self.solved = int(d["hearts"]), int(d["solved"])
            self.breaks = {str(k): int(v) for k, v in d["breaks"].items()}
            self.friends = {k: int(v) for k, v in d.get("friends", {}).items() if k in P.PETS}
            self.gifts = {k: int(v) for k, v in d.get("gifts", {}).items() if k in P.PETS}
            self.gift_day = str(d.get("gift_day", ""))
            day, grown = d.get("grown", ("", {}))
            self.grown = str(day), {str(k): int(v) for k, v in grown.items()}
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            pass

    def add(self, hearts=0, solved=0, breaks=0, pet=None):
        """Add to the totals. Returns the name of an outfit if this unlocked one."""
        if pet and hearts:
            day = date.today().isoformat()
            if self.grown[0] != day:
                self.grown = day, {}
            more = min(hearts, DAILY_HEARTS - self.grown[1].get(pet, 0))
            if more > 0:
                self.grown[1][pet] = self.grown[1].get(pet, 0) + more
                self.friends[pet] = self.friends.get(pet, 0) + more
        before = self.hearts
        self.hearts += hearts
        self.solved += solved
        if breaks:
            day = date.today().isoformat()
            self.breaks[day] = self.breaks.get(day, 0) + breaks
        self.save()
        return next((P.OUTFITS[k] for k, need in UNLOCKS.items() if before < need <= self.hearts), None)

    def save(self):
        Buddy.write(self.path, dict(hearts=self.hearts, solved=self.solved, breaks=self.breaks, friends=self.friends,
                                    grown=self.grown, gifts=self.gifts, gift_day=self.gift_day))

    def level(self, pet):
        """How close you are, from 0 to 3."""
        return sum(self.friends.get(pet, 0) >= need for need, _ in LEVELS)

    def friendship(self, pet):
        """One line on it, like "Friend · 7 of 15 ♥"."""
        n, level = self.friends.get(pet, 0), self.level(pet)
        name = LEVELS[level - 1][1] + " · " if level else ""
        return name + (f"{n} of {LEVELS[level][0]} ♥" if level < len(LEVELS) else f"{n} ♥")

    def next_gift(self, pet):
        """What this pet could bring today, if anything."""
        n = self.gifts.get(pet, 0)
        if self.level(pet) < len(LEVELS) or n >= len(C.GIFTS[pet]) or self.gift_day == date.today().isoformat():
            return None
        return C.GIFTS[pet][n]

    def take_gift(self, pet):
        self.gifts[pet], self.gift_day = self.gifts.get(pet, 0) + 1, date.today().isoformat()
        self.save()

    def today(self):
        return self.breaks.get(date.today().isoformat(), 0)

    def streak(self):
        """Days in a row with a break. Today only counts once you've taken one, and a weekend off doesn't end it."""
        day, n = date.today(), 0
        if not self.breaks.get(day.isoformat()):
            day -= timedelta(days=1)
        while (took := bool(self.breaks.get(day.isoformat()))) or day.weekday() > 4:
            n, day = n + took, day - timedelta(days=1)
        return n


def birthday(text):
    """[month, day] from words like "14 March", or None."""
    for form in ("%d %B", "%d %b", "%B %d", "%b %d"):
        try:
            d = datetime.strptime(" ".join(text.replace(".", " ").split()) + " 2000", form + " %Y")     # a leap year
            return [d.month, d.day]
        except ValueError:
            pass
    return None


def some(n, word):
    return f"{n} {word}" + ("" if n == 1 else "s")


class Library(Gtk.Window):
    """The app's own window. Its tabs swap what's in the middle, and everything else stays where it is.

    It's a regular window, since saved items and topics need scrolling and typing.
    """
    IDEAS = ("React", "Startups", "Cybersecurity", "Cricket", "Space", "Gaming", "Climate", "Movies")
    size = None

    def __init__(self, app):
        super().__init__(title="Desktop Buddy", decorated=False, resizable=False)
        self.app, self.page, self.scroll = app, "settings", None
        self.set_visual(self.get_screen().get_rgba_visual())
        self.set_app_paintable(True)
        self.set_keep_above(True)
        self.connect("delete-event", lambda *_: self.hide() or True)
        self.connect("key-press-event", lambda _w, e: self.hide() or True if e.keyval == Gdk.KEY_Escape else False)

    def open(self, page):
        if self.size is None and page != "settings":
            self.page = "settings"
            self.build()                     # the fullest page decides the size of them all
        self.page = page
        self.build()
        if not self.get_visible():
            ax, ay, aw, ah = self.app.area
            self.move(ax + (aw - self.size[0]) // 2, ay + (ah - self.size[1]) // 2)
        self.show_all()
        self.present_with_time(Gtk.get_current_event_time())
        if page == "topics":
            self.entry.grab_focus()

    def build(self):
        app, pages = self.app, {"settings": self.settings_page, "play": self.play_page, "saved": self.saved_page,
                                "topics": self.topics_page, "friends": self.friends_page}
        old = (self.scroll.page, self.scroll.get_vadjustment().get_value()) if self.scroll else (None, 0)
        if self.get_child():
            self.get_child().destroy()
        box = styled(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14 * S), "card", "library")
        self.add(box)

        top, handle = Gtk.Box(spacing=10 * S), Gtk.EventBox()       # drag the window by its header
        handle.connect("button-press-event", lambda _w, e: self.begin_move_drag(e.button, int(e.x_root), int(e.y_root), e.time))
        handle.add(top)
        pet = app.badge.pet or app.pet or "dog"
        top.pack_start(Gtk.Image.new_from_pixbuf(to_pixbuf(P.face(pet, 44 * S))), False, False, 0)
        words = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        words.pack_start(make_label("Desktop Buddy", "head"), False, False, 0)
        app.status = make_label(app.next_visit(), "note")
        words.pack_start(app.status, False, False, 0)
        top.pack_start(words, True, True, 0)
        close = make_button("×", self.hide, "round")
        close.set_valign(Gtk.Align.START)
        top.pack_end(close, False, False, 0)
        box.pack_start(handle, False, False, 0)

        saved = f"Saved ({len(app.saved)})" if app.saved else "Saved"
        tabs = Gtk.Box(spacing=8 * S, homogeneous=True)
        for page, name in (("settings", "⚙  Settings"), ("play", "▶  Play now"), ("saved", f"★  {saved}"), ("topics", "✎  My topics"),
                           ("friends", "♥  Friends")):
            tabs.pack_start(make_button(name, lambda p=page: self.open(p), "tab", "on" if page == self.page else None), True, True, 0)
        box.pack_start(tabs, False, False, 0)

        self.scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, propagate_natural_height=self.size is None)
        self.scroll.page = self.page
        rows = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10 * S)
        self.scroll.add(rows)
        pages[self.page](box, rows)
        box.pack_start(self.scroll, True, True, 0)

        foot = Gtk.Box(spacing=8 * S)
        foot.pack_start(make_button("Pause for 1 hour", app.pause), False, False, 0)
        foot.pack_end(make_button("Quit", app.quit, "plain"), False, False, 0)
        box.pack_start(foot, False, False, 0)
        box.show_all()
        if self.size is None:
            size = box.get_preferred_size()[1]
            self.size = size.width, min(size.height, self.app.area[3])       # it scrolls on a small screen
        box.set_size_request(*self.size)
        if old[0] == self.page and old[1]:   # stay at the same place after a change
            GLib.idle_add(lambda bar=self.scroll.get_vadjustment(): bar.set_value(old[1]) and False)

    def settings_page(self, _box, rows):
        rows.set_spacing(14 * S)
        settings = styled(Gtk.Box(orientation=Gtk.Orientation.VERTICAL), "settings")
        for i, row in enumerate(self.app.settings_rows()):
            settings.pack_start(styled(row, "first" if not i else None), False, False, 0)
        rows.pack_start(settings, False, False, 0)
        rows.pack_start(make_label("What pets bring", "title"), False, False, 0)
        for i, (name, (_, kinds)) in enumerate(C.GROUPS.items()):
            rows.pack_start(self.app.kind_chips(i, name, [k for k in kinds if k != "brief"]), False, False, 0)

    @staticmethod
    def list_row(name, remove, note=None):
        row = styled(Gtk.Box(spacing=8 * S), "row")
        words = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER)
        words.pack_start(make_label(name), False, False, 0)
        if note:
            words.pack_start(make_label(note, "note"), False, False, 0)
        row.pack_start(words, True, True, 0)
        row.pack_end(make_button("Remove", remove), False, False, 0)
        return row

    @staticmethod
    def in_columns(widgets, columns):
        grid = Gtk.Grid(column_spacing=8 * S, row_spacing=8 * S, column_homogeneous=True)
        for i, w in enumerate(widgets):
            w.set_hexpand(True)
            grid.attach(w, i % columns, i // columns, 1, 1)
        return grid

    def play_page(self, _box, rows):
        rows.pack_start(make_label("Pick anything and a pet will come over with it.", "note"), False, False, 0)
        for i in (3, 1, 2, 0):                         # games first
            name, (_, kinds) = list(C.GROUPS.items())[i]
            chip = styled(Gtk.Label(label=name), "chip", f"g{i}")
            chip.set_halign(Gtk.Align.START)
            rows.pack_start(chip, False, False, 0)
            rows.pack_start(self.in_columns([self.activity(k) for k in kinds], 4), False, False, 0)

    def activity(self, kind):
        """A button that starts this. A game that belongs to a pet shows its face."""
        b = make_button(C.KINDS[kind], lambda: self.start(kind))
        if kind in C.OWNER:
            words = b.get_child()
            b.remove(words)
            row = Gtk.Box(spacing=6 * S, halign=Gtk.Align.CENTER)
            row.pack_start(Gtk.Image.new_from_pixbuf(to_pixbuf(P.face(C.OWNER[kind], 26 * S))), False, False, 0)
            row.pack_start(words, False, False, 0)
            b.add(row)
        return b

    def start(self, kind):
        self.hide()
        self.app.play(kind)

    def saved_page(self, _box, rows):
        if not self.app.saved:
            rows.pack_start(make_label("Nothing saved yet. Click the ☆ on a pet's bubble to keep something here.",
                                       "note", width=80), False, False, 0)
        for item in reversed(self.app.saved):
            row = styled(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6 * S), "row")
            row.pack_start(make_label(item["title"], width=76), False, False, 0)
            if item.get("text"):
                row.pack_start(make_label(item["text"], "note", width=84), False, False, 0)
            line = Gtk.Box(spacing=8 * S)
            line.pack_start(make_label(f"{C.KINDS.get(item['kind'], '')} · {item['when']}", "note"), True, True, 0)
            line.pack_end(make_button("Remove", lambda i=item: (self.app.toggle_saved(i), self.build())), False, False, 0)
            if item.get("url"):
                line.pack_end(make_button("Open", lambda i=item: open_link(i["url"]), "main"), False, False, 0)
            row.pack_start(line, False, False, 0)
            rows.pack_start(row, False, False, 0)

    def topics_page(self, box, rows):
        box.pack_start(make_label("Pets will bring you news about anything you add here. "
                                  "Topics are looked up on Google News.", "note", width=90), False, False, 0)
        line = Gtk.Box(spacing=8 * S)
        self.entry = Gtk.Entry(placeholder_text="Add a topic, like React or cricket", max_length=40)
        self.entry.connect("activate", lambda e: self.add_topic(e.get_text()))
        line.pack_start(self.entry, True, True, 0)
        line.pack_start(make_button("Add", lambda: self.add_topic(self.entry.get_text()), "main"), False, False, 0)
        box.pack_start(line, False, False, 0)
        mine = self.app.cfg["topics"]
        if mine:
            rows.pack_start(self.in_columns([self.list_row(n, lambda n=n: self.drop_topic(n)) for n in mine], 2), False, False, 0)
        ideas = [i for i in self.IDEAS if i.lower() not in {m.lower() for m in mine}]
        if ideas and len(mine) < 10:
            rows.pack_start(make_label("Ideas", "title"), False, False, 0)
            rows.pack_start(self.in_columns([make_button("+ " + n, lambda n=n: self.add_topic(n)) for n in ideas], 4), False, False, 0)
        learn = [t["name"] for t in self.app.cfg["learn"]]
        if learn:
            rows.pack_start(make_label("Learning", "title"), False, False, 0)
            rows.pack_start(make_label("One short lesson a day, and a question about it the next day. They also come first in AI articles.",
                                       "note", width=90), False, False, 0)
            rows.pack_start(self.in_columns([self.list_row(n, lambda n=n: (self.app.stop_learning(n), self.open("topics")),
                                                           self.app.lessons.note(n))
                                             for n in learn], 2), False, False, 0)

    def friends_page(self, box, rows):
        app, got = self.app, self.app.progress
        top = Gtk.Box(spacing=16 * S)
        size = 120 * S
        pet = app.pet or "dog"
        top.pack_start(Gtk.Image.new_from_pixbuf(to_pixbuf(P.render(pet, size, "happy", 0.3, app.outfit()))), False, False, 0)
        facts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4 * S, valign=Gtk.Align.CENTER)
        facts.pack_start(make_label(some(got.hearts, "heart"), "head"), False, False, 0)
        coming = next(((k, n) for k, n in UNLOCKS.items() if n > got.hearts), None)
        facts.pack_start(make_label(f"{some(coming[1] - got.hearts, 'more heart')} to unlock the {P.OUTFITS[coming[0]].lower()}"
                                    if coming else "Every outfit is unlocked!", "note"), False, False, 0)
        facts.pack_start(make_label(f"{some(got.today(), 'break')} today · {got.streak()}-day streak · "
                                    f"{some(got.solved, 'puzzle')} solved", "note"), False, False, 0)
        top.pack_start(facts, True, True, 0)
        box.pack_start(top, False, False, 0)
        rows.pack_start(make_label("Your friends", "title"), False, False, 0)
        rows.pack_start(make_label("Click one to call it over. You get closer with pats, treats, games, puzzles and breaks, "
                                   "a little each day.", "note", width=90), False, False, 0)
        rows.pack_start(self.in_columns([self.friend(pet) for pet in P.PETS], 3), False, False, 0)
        gifts = [icon for pet in P.PETS for icon, _ in C.GIFTS[pet][:got.gifts.get(pet, 0)]]
        if gifts:
            rows.pack_start(make_label("Gifts from best friends", "title"), False, False, 0)
            rows.pack_start(make_label("  ".join(gifts), "gifts", width=40), False, False, 0)
        rows.pack_start(make_label("What should pets wear?", "title"), False, False, 0)
        buttons = []
        choices = [("season", "Seasonal"), ("none", "Nothing")] + [(k, P.OUTFITS[k]) for k in UNLOCKS]
        for k, name in choices:
            locked = UNLOCKS.get(k, 0) > got.hearts
            b = make_button(f"{name} · {UNLOCKS[k]} ♥" if locked else name, lambda k=k: self.dress(k),
                            "tab", "on" if k == app.cfg["outfit"] else None)
            b.set_sensitive(not locked)
            buttons.append(b)
        rows.pack_start(self.in_columns(buttons, 4), False, False, 0)
        rows.pack_start(make_label("Your birthday", "title"), False, False, 0)
        mine = app.cfg["birthday"]
        if mine:
            day = date(2000, *mine).strftime("%-d %B")
            rows.pack_start(self.in_columns([self.list_row(day, lambda: self.set_birthday(None))], 2), False, False, 0)
        else:
            line = Gtk.Box(spacing=8 * S)
            self.when = Gtk.Entry(placeholder_text="Like 14 March", max_length=20, width_chars=18)
            # Left alone until it's clicked: with the cursor in it, the page would scroll down to it.
            self.when.set_can_focus(False)
            self.when.connect("button-press-event", lambda e, _: e.set_can_focus(True) or e.grab_focus())
            self.when.connect("activate", lambda e: self.set_birthday(e.get_text()))
            line.pack_start(self.when, False, False, 0)
            line.pack_start(make_button("Save", lambda: self.set_birthday(self.when.get_text()), "main"), False, False, 0)
            rows.pack_start(line, False, False, 0)

    def friend(self, pet):
        """A pet with how close you are. Clicking it calls it over."""
        b, row = make_button("", lambda: self.app.call(pet), "friend"), Gtk.Box(spacing=8 * S)
        b.remove(b.get_child())
        row.pack_start(Gtk.Image.new_from_pixbuf(to_pixbuf(P.face(pet, 42 * S))), False, False, 0)
        words = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER)
        words.pack_start(make_label(P.PETS[pet]["name"]), False, False, 0)
        words.pack_start(make_label(self.app.progress.friendship(pet), "note"), False, False, 0)
        row.pack_start(words, True, True, 0)
        b.add(row)
        return b

    def set_birthday(self, text):
        found = birthday(text) if text else None
        if text and not found:
            return                           # not a date, so leave it there to fix
        self.app.cfg["birthday"] = found
        self.app.save()
        self.open("friends")

    def dress(self, outfit):
        self.app.cfg["outfit"] = outfit
        self.app.frames.clear()
        self.app.save()
        self.open("friends")

    def add_topic(self, name):
        name, mine = " ".join(name.split()), self.app.cfg["topics"]
        if name and len(mine) < 10 and name.lower() not in {m.lower() for m in mine}:
            mine.append(name)
            self.app.topics_changed()
        self.open("topics")

    def drop_topic(self, name):
        self.app.cfg["topics"].remove(name)
        self.app.topics_changed()
        self.open("topics")


class Bubble(Popup):
    """The speech bubble. It pops up softly, and its tail points at the pet."""

    def __init__(self, area, on_event):
        super().__init__()
        self.area, self.on_event = area, on_event
        self.at, self.age = None, 99
        self.kind, self.shown = None, 0      # what's in it, and how many it has shown
        self.last = False                    # the last thing of this visit?
        self.connect("size-allocate", lambda *_: self.place())

    def fill(self, pet, kind, text, x, bottom, buttons=(), picks=(), head=None, note=None,
             text_class=None, bar=False, more=True, setup=None, save=None, tiles=(), across=4):
        if self.get_child():
            self.get_child().destroy()
        self.kind, self.shown = kind, self.shown + 1
        group = group_class(kind)
        box = styled(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=9 * S), "card", pet)

        top = Gtk.Box(spacing=8 * S)
        top.pack_start(styled(Gtk.Label(label=C.KINDS.get(kind) or SPECIAL[kind]), "chip", group), False, False, 0)
        top.pack_start(styled(Gtk.Label(label=P.PETS[pet]["name"]), "who"), False, False, 0)
        top.pack_end(make_button("×", lambda: self.on_event(BYE), "round"), False, False, 0)
        if save:
            star = make_button("★" if self.is_saved(save) else "☆", lambda: flip(), "round", "star",
                               "on" if self.is_saved(save) else None)
            star.set_tooltip_text("Save for later")

            def flip():
                on = self.toggle_saved(save)
                star.get_child().set_text("★" if on else "☆")
                (star.get_style_context().add_class if on else star.get_style_context().remove_class)("on")
            top.pack_end(star, False, False, 0)
        box.pack_start(top, False, False, 0)

        self.head = self.text = self.bar = None
        if setup:
            box.pack_start(make_label(setup, "note"), False, False, 0)
        if head:
            self.head = make_label(head, "head" if not bar else "count")
            box.pack_start(self.head, False, False, 0)
        if text:
            self.text = make_label(text, text_class)
            box.pack_start(self.text, False, False, 0)
        if note:
            box.pack_start(make_label(note, "note"), False, False, 0)
        if bar:
            track = styled(Gtk.Box(), "track")
            track.set_size_request(230 * S, -1)
            self.bar = styled(Gtk.Box(), "bar", group)
            track.pack_start(self.bar, False, False, 0)
            box.pack_start(track, False, False, 0)
        many = len(picks) > 6                 # two columns, so a long list still fits the screen
        table = Gtk.Grid(column_spacing=9 * S, row_spacing=9 * S, column_homogeneous=True)
        if many:
            box.pack_start(table, False, False, 0)
        for n, (key, words, *look) in enumerate(picks):       # full-width answers
            title, _, small = words.partition("\n")
            b = make_button(title, lambda k=key: self.on_event(k), "pick", *(look or [group]), left=True)
            if small:                         # a headline, with its source underneath
                b.remove(b.get_child())
                both = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
                both.pack_start(make_label(title, width=40 if many else 48), False, False, 0)
                both.pack_start(make_label(small, "note", width=40 if many else 48), False, False, 0)
                b.add(both)
            b.set_sensitive(key is not None)
            if many:
                half = (len(picks) + 1) // 2
                table.attach(b, n // half, n % half, 1, 1)
            else:
                box.pack_start(b, False, False, 0)
        self.tiles = []
        if tiles:                             # a board of squares, which tile() can change
            board = Gtk.Grid(column_spacing=8 * S, row_spacing=8 * S, halign=Gtk.Align.CENTER)
            for i, (words, *look) in enumerate(tiles):
                self.tiles.append(make_button(words, lambda i=i: self.on_event(("tile", i)), "tile", *look))
                board.attach(self.tiles[i], i % across, i // across, 1, 1)
            box.pack_start(board, False, False, 0)
        if buttons or more:
            row = Gtk.Box(spacing=8 * S)
            for key, words in buttons:
                row.pack_start(make_button(words, lambda k=key: self.on_event(k), "go", group), False, False, 0)
            if more:
                words, event = ("Back to work", BYE) if self.last else ("Something else", NEXT)
                row.pack_start(make_button(words, lambda: self.on_event(event)), False, False, 0)
            box.pack_start(row, False, False, 0)

        over = Gtk.Overlay()
        over.add(box)
        tail = tail_picture(P.PETS[pet]["line"])
        tail.set_halign(Gtk.Align.START)
        tail.set_valign(Gtk.Align.END)
        # The tail hangs from the card's bottom edge, inside the shadow margin.
        box.set_margin_bottom(9 * S)
        tail.set_margin_bottom(9 * S + PAD - round(17.8 * S))
        over.add_overlay(tail)
        over.set_overlay_pass_through(tail, True)
        self.add(over)
        over.show_all()
        w = over.get_preferred_size()[1].width
        self.at, self.age = (x, bottom), 0
        spot = x - self.left_edge(w) - 13 * S
        tail.set_margin_start(round(min(max(spot, PAD + 18 * S), w - PAD - 50 * S)))
        Gtk.Widget.set_opacity(self, 0)
        self.resize(1, 1)
        self.show_all()
        self.place()

    def tile(self, i, words=None, **looks):
        """Change what a tile says, or switch some of its looks on or off."""
        if words is not None:
            self.tiles[i].get_child().set_text(words)
        ctx = self.tiles[i].get_style_context()
        for name, on in looks.items():
            (ctx.add_class if on else ctx.remove_class)(name)

    def progress(self, k):
        self.bar.set_size_request(max(8 * S, round(230 * S * min(1, k))), -1)

    def step(self):
        """Called every frame, to fade and slide in."""
        if self.age < 7 and self.get_visible():
            self.age += 1
            Gtk.Widget.set_opacity(self, self.age / 7)
            self.place()

    def left_edge(self, w):
        ax, _, aw, _ = self.area
        return min(max(self.at[0] - w / 2, ax), ax + aw - w)

    def place(self):
        if self.at:
            w, h = self.get_size()
            slide = (1 - min(1, self.age / 7)) ** 2 * 12 * S
            self.move(round(self.left_edge(w)), round(max(self.at[1] - h + slide, self.area[1])))


class Badge(Popup):
    """The little face that waits in the bottom-right corner until it's clicked."""
    SIZE = 58 * S

    def __init__(self, area, on_click, on_menu, on_close):
        super().__init__()
        self.area, self.pet, self.timer, self.hover = area, None, 0, False
        self.on_click, self.on_menu, self.on_close = on_click, on_menu, on_close
        self.pic = Gtk.Image()
        self.tag = None                      # why it's there, if it has news: one of TAGS
        self.words = styled(Gtk.Label(valign=Gtk.Align.CENTER, no_show_all=True), "tag")
        row = Gtk.Box()
        row.pack_start(self.words, False, False, 0)
        row.pack_start(self.pic, False, False, 0)
        self.add(row)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.ENTER_NOTIFY_MASK
                        | Gdk.EventMask.LEAVE_NOTIFY_MASK)
        self.connect("button-press-event", self.pressed)
        self.connect("enter-notify-event", lambda *_: self.set_hover(True))
        self.connect("leave-notify-event", lambda *_: self.set_hover(False))

    def set_hover(self, on):
        self.hover = on
        self.draw(1.08 if on else 1.0)

    def pressed(self, _w, e):
        if e.type != Gdk.EventType.BUTTON_PRESS:
            return True
        # The click in the drawing's own units, measured from its centre.
        left = self.words.get_preferred_size()[1].width if self.tag else 0
        x, y = (v / self.SIZE * 100 - 50 for v in (e.x - left, e.y))
        on_close = self.hover and math.hypot(x - P.CORNER[0] * 1.08, y - P.CORNER[1] * 1.08) < 20
        if e.button == 3:
            self.on_menu()
        elif e.button == 1:
            (self.on_close if on_close else self.on_click)()
        return True

    def draw(self, zoom):
        if self.pet:
            self.pic.set_from_pixbuf(to_pixbuf(P.badge(self.pet, self.SIZE, zoom, close=self.hover, look=self.look)))

    look = None

    TAGS = {"brief": "Your AI brief", "alert": "Big AI news", "week": "Your week in AI",
            "newyear": "Happy New Year!", "birthday": "Happy birthday!"}

    def appear(self, pet, look=None, tag=None):
        self.pet, self.look, self.hover, self.tag = pet, look, False, tag
        ax, ay, aw, ah = self.area
        self.draw(0.1)
        self.words.set_text(self.TAGS.get(tag, ""))
        self.words.set_visible(bool(tag))
        wide = self.SIZE + (self.words.get_preferred_size()[1].width if tag else 0)
        self.resize(wide, self.SIZE)
        self.move(ax + aw - wide - 6 * S, ay + ah - self.SIZE - 6 * S)
        self.show_all()
        self.get_window().set_cursor(Gdk.Cursor.new_from_name(self.get_display(), "pointer"))
        began = time.monotonic()

        def pop():                            # one soft bounce, then it's a still picture
            t = min(1, (time.monotonic() - began) / 0.45)
            self.draw(1 - (1 - t) ** 2 * math.cos(t * 5) * 0.9)
            if t >= 1:
                self.timer = 0
            return t < 1
        self.stop()
        self.timer = GLib.timeout_add(1000 // FPS, pop)

    def stop(self):
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = 0

    def vanish(self):
        self.stop()
        self.pet = self.tag = None
        self.hide()


class Buddy(Gtk.Application):
    def __init__(self, opts):
        super().__init__(application_id="local.desktopbuddy.app")
        self.opts = opts
        self.cfg = {"minutes": 20, "off": [], "topics": [], "learn": [], "tools": [], "sound": False, "outfit": "season",
                    "brief": 9, "alerts": True, "birthday": None,
                    "work": {"on": False, "from": 9, "to": 17}}
        try:
            with open(SETTINGS) as f:
                saved = json.load(f)
            self.cfg["minutes"] = max(1, int(saved.get("minutes", 20)))
            self.cfg["off"] = [k for k in saved.get("off", []) if k in C.KINDS]
            self.cfg["topics"] = [str(t)[:40] for t in saved.get("topics", [])][:10]
            self.cfg["learn"] = C.Learning.tidy(saved.get("learn"))
            self.cfg["tools"] = C.tidy_tools(saved.get("tools"))
            self.cfg["alerts"] = saved.get("alerts") is not False
            self.cfg["brief"] = min(max(int(saved.get("brief", 9)), 0), 23)
            self.cfg["sound"] = saved.get("sound") is True
            if saved.get("outfit") in {"none", *UNLOCKS}:
                self.cfg["outfit"] = saved["outfit"]
            try:
                born = date(2000, *saved["birthday"])
                self.cfg["birthday"] = [born.month, born.day]
            except (KeyError, TypeError, ValueError):
                pass
            work = saved.get("work") or {}
            begin, end = int(work.get("from", 9)), int(work.get("to", 17))
            if 0 <= begin < end <= 24:
                self.cfg["work"] = {"on": work.get("on") is True, "from": begin, "to": end}
        except (OSError, ValueError, TypeError, AttributeError):
            pass
        self.progress, self.flash = Progress(PROGRESS), None
        self.saved = []
        try:
            with open(SAVED) as f:
                self.saved = [i for i in json.load(f) if i["kind"] and i["title"] and i["when"]]
        except (OSError, ValueError, TypeError, KeyError):
            pass
        self.feeds, self.bag = C.Feeds(FOUND), C.Bag(HISTORY)
        self.lessons = lessons.Lessons(LESSONS, QUESTIONS)
        self.feeds.wanted = self.cfg["topics"]
        self.feeds.learning = C.Learning(self.cfg["learn"])
        self.feeds.tools = self.cfg["tools"]
        self.pet, self.script, self.timer = None, None, 0
        self.event = None
        self.frame, self.frames = 0, {}

    # ---- start, schedule, settings ----------------------------------------
    def do_startup(self):
        Gtk.Application.do_startup(self)
        self.hold()
        css = Gtk.CssProvider()
        css.load_from_data(make_css().encode())
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, 800)
        d = Gdk.Display.get_default()
        r = (d.get_primary_monitor() or d.get_monitor(0)).get_workarea()
        self.area = (r.x, r.y, r.width, r.height)
        self.floor = r.y + r.height
        self.screens, self.checking = self.screen_layout(), 0
        for change in ("monitors-changed", "size-changed"):
            Gdk.Screen.get_default().connect(change, lambda *_: self.on_screens_changed())
        self.body = Sprite(self.area)
        self.extra = Sprite(self.area)       # the ball, or a heart
        self.hoop = Sprite(self.area)
        self.stage = Sprite(self.area)       # the cups, or the flies
        self.second = Sprite(self.area)      # a pet that came along
        self.sky = Sprite(self.area)         # confetti, which lets clicks through
        self.sky.connect_after("map", ignore_clicks)          # GTK resets this while a window opens
        self.bubble = Bubble(self.area, self.send)
        self.bubble.is_saved, self.bubble.toggle_saved = self.is_saved, self.toggle_saved
        self.library = Library(self)
        for name, run in (("play", lambda: self.show_library("play")), ("friends", lambda: self.show_library("friends")),
                          ("saved", lambda: self.show_library("saved")), ("topics", lambda: self.show_library("topics")),
                          ("settings", lambda: self.show_library("settings")), ("quit", self.quit)):
            action = Gio.SimpleAction.new(name, None)
            action.connect("activate", lambda _a, _p, run=run: run())
            self.add_action(action)
        action = Gio.SimpleAction.new("start", GLib.VariantType.new("s"))
        action.connect("activate", lambda _a, kind: self.play(kind.get_string()) if kind.get_string() in C.KINDS else None)
        self.add_action(action)
        for w in (self.body, self.second, self.extra, self.bubble):
            w.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        self.body.connect("button-press-event", self.on_click)
        self.second.connect("button-press-event", self.on_click)
        self.stage.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.POINTER_MOTION_MASK)
        self.stage.connect("motion-notify-event", lambda _w, e: setattr(self, "mouse", e.x_root))
        self.stage.connect("button-press-event", self.on_stage)
        self.body.add_events(Gdk.EventMask.ENTER_NOTIFY_MASK)
        self.body.connect("enter-notify-event", lambda *_: self.on_point())
        self.extra.add_events(Gdk.EventMask.BUTTON_RELEASE_MASK | Gdk.EventMask.BUTTON1_MOTION_MASK)
        self.extra.connect("button-press-event", self.on_ball_grab)
        self.extra.connect("motion-notify-event", self.on_ball_drag)
        self.extra.connect("button-release-event", self.on_ball_drop)
        self.bubble.connect("button-press-event", self.on_bubble_click)
        self.badge = Badge(self.area, self.start_visit, self.show_panel, self.dismiss)
        self.alerts = None                   # GNOME's Do Not Disturb switch
        source = Gio.SettingsSchemaSource.get_default()
        if source and source.lookup("org.gnome.desktop.notifications", True):
            self.alerts = Gio.Settings.new("org.gnome.desktop.notifications")
            self.alerts.connect("changed::show-banners", lambda *_: self.on_quiet_change())
            self.alerts.get_boolean("show-banners")      # needed before changes are reported
        self.refresh()
        GLib.timeout_add_seconds(30, lambda: (self.refresh(), self.look_out()) and True)

    refreshed = 0

    def refresh(self):
        """Look for new things every ten minutes, or sooner after being offline or asleep."""
        fresh = time.time() - self.feeds.ai_at < 3600
        if time.time() - self.refreshed > (600 if fresh else 90):
            self.refreshed = time.time()
            self.feeds.refresh()

    @staticmethod
    def screen_layout():
        d = Gdk.Display.get_default()
        out = []
        for i in range(d.get_n_monitors()):
            m = d.get_monitor(i)
            g = m.get_geometry()
            out.append((m.is_primary(), g.x, g.y, g.width, g.height))
        return out

    def on_screens_changed(self):
        """A monitor was plugged in or out: once things settle, restart to fit the new layout."""
        if self.checking:
            GLib.source_remove(self.checking)

        def settle():
            now = self.screen_layout()
            if self.script and now:
                return True                  # a pet is out, so look again when it's gone
            self.checking = 0
            if now and now != self.screens:
                self.restart()
            return False
        self.checking = GLib.timeout_add_seconds(3, settle)

    def restart(self):
        env = {k: v for k, v in os.environ.items() if k not in ("BUDDY_SCALE", "GDK_SCALE")}
        if not self.badge.pet and self.due_at:
            env["BUDDY_WAIT"] = str(max(1, round(self.due_at - time.monotonic())))
        if self.paused_until > time.monotonic():
            env["BUDDY_PAUSED"] = str(round(self.paused_until - time.monotonic()))
        sys.stdout.flush()
        os.execve(sys.executable, [sys.executable, os.path.join(HERE, "buddy.py")], env)

    due_at = None

    def do_activate(self):
        """Runs on launch, and again whenever the app is started a second time."""
        first, self.started = not self.started, True
        wait = os.environ.pop("BUDDY_WAIT", "") if first else ""
        paused = os.environ.pop("BUDDY_PAUSED", "") if first else ""
        if paused.isdigit():
            self.paused_until = time.monotonic() + int(paused)
        if wait.isdigit():
            self.schedule(int(wait) / 60)    # restarted for new screens: keep the old visit time
        elif first and not self.opts.kind and not self.opts.pet:
            self.remind()                    # wait in the corner until clicked
        elif self.script is None:
            live = {"brief": "ai"}.get(self.opts.kind, self.opts.kind)
            live = live if live in ("ai", "news", "today", "topics") else None
            if live and not getattr(self.feeds, live):
                # Asked for something that's downloading right now: wait for it, up to 20 seconds.
                give_up = time.monotonic() + 20

                def ready():
                    if getattr(self.feeds, live) or time.monotonic() > give_up:
                        self.start_visit()
                        return False
                    return True
                GLib.timeout_add(300, ready)
                return
            # On the very first run, give the downloads a moment.
            GLib.timeout_add(50 if self.feeds.pool else 2500, self.start_visit)

    def quiet(self):
        return bool(self.alerts) and not self.alerts.get_boolean("show-banners")

    def on_quiet_change(self):
        if self.quiet() and self.badge.pet:
            self.badge.vanish()
            self.schedule(1)

    def remind(self):
        """It's time: show a pet's face in the corner. It only comes over when clicked."""
        if self.script is None and not self.badge.pet:
            if self.quiet():
                self.schedule(1)             # look again in a minute
            else:
                self.new_pet()
                look = self.look() if self.working() else None
                self.badge.appear(self.pet, look and look._replace(tie=None), self.news_tag())
        return False

    # ---- the AI brief and big news ----------------------------------------
    paused_until = 0

    def brief_due(self):
        """Is it a weekday, late enough, and has today's brief not been given yet? Hour 0 means at login."""
        now = self.now()
        return ("brief" not in self.cfg["off"] and now.weekday() < 5 and now.hour >= (self.cfg["brief"] or EARLY)
                and bool(self.feeds.ai) and time.time() - self.feeds.ai_at < 2 * 3600       # not last night's news
                and not self.bag.seen("brief", now.date().isoformat()))

    def week_due(self):
        """Is it Friday afternoon, with this week's stories not shown yet?"""
        now = self.now()
        return ("week" not in self.cfg["off"] and now.weekday() == WEEK_DAY and now.hour >= WEEK_HOUR
                and len(self.feeds.week) >= 5 and not self.bag.seen("week", now.date().isoformat()))

    def special(self):
        """Today's greeting, if there's one you haven't had, as (tag, what to remember)."""
        today = self.now().date()
        for tag, on in (("birthday", self.cfg["birthday"] == [today.month, today.day]),
                        ("newyear", today.month == 1 and today.day <= 7)):       # the first time you're back
            if on and not self.bag.seen("days", f"{tag} {today.year}"):
                return tag, f"{tag} {today.year}"
        return None

    def fresh_ai(self):
        """AI stories you haven't been shown under any headline, best first."""
        return [s for s in self.feeds.ai if not any(self.bag.seen("ai", t) for t in s.titles or (s.title,))]

    def told(self, *stories):
        self.bag.note("ai", *(t for s in stories for t in (s.title, *s.titles)))

    def big_news(self):
        """The story worth an alert now, if any: new, major, and at most two a day."""
        day = self.now().date().isoformat()
        if not self.cfg["alerts"] or all(self.bag.seen("alerts", f"{day} {n}") for n in (1, 2)):
            return None
        return next((s for s in self.fresh_ai() if s.major and s.age() < 1.5), None)

    def alerted(self):
        day = self.now().date().isoformat()
        self.bag.note("alerts", f"{day} {2 if self.bag.seen('alerts', f'{day} 1') else 1}")

    def news_tag(self):
        day = self.special()
        return (day[0] if day else "brief" if self.brief_due() else "week" if self.week_due()
                else "alert" if self.big_news() else None)

    def look_out(self):
        """Every half minute: is there a greeting or news to show in the corner?"""
        if self.script or self.library.get_visible() or self.quiet() or time.monotonic() < self.paused_until:
            return
        tag = self.news_tag()
        if tag and tag != self.badge.tag:
            self.badge.vanish()
            self.remind()

    def dismiss(self):
        """The corner face was closed: try again at the next visit time, without the same news."""
        if self.badge.tag == "brief":
            self.bag.note("brief", self.now().date().isoformat())
        elif self.badge.tag == "week":
            self.bag.note("week", self.now().date().isoformat())
        elif self.badge.tag in ("newyear", "birthday") and (day := self.special()):
            self.bag.note("days", day[1])
        elif self.badge.tag == "alert" and (story := self.big_news()):
            self.told(story)
            self.alerted()
        self.badge.vanish()
        self.schedule(self.gap())

    def start_visit(self, pet=None):
        """Bring over the pet in the corner with what it has, or the given one."""
        if self.script is None:
            if self.timer:
                GLib.source_remove(self.timer)
                self.timer = 0
            called = pet or self.badge.pet
            if self.badge.tag and not pet and not self.opts.kind:
                self.opts.kind = "day" if self.badge.tag in ("newyear", "birthday") else self.badge.tag
            self.badge.vanish()
            self.event = None
            self.script = self.visit(called)
            GLib.timeout_add(1000 // FPS, self.tick)
        return False

    def play(self, kind):
        """Start an activity right now, whatever is going on. If it's one pet's own game, that pet brings it."""
        pet = C.OWNER.get(kind)
        self.library.hide()
        self.pausing = False
        self.opts.kind = kind
        if self.script is None:
            self.start_visit(pet)
        else:
            self.pet, self.jump = pet or self.pet, True      # the next frame switches over

    def call(self, pet):
        """Bring this pet over, also if another one is out."""
        self.library.hide()
        self.pausing = False
        if self.script is None:
            self.start_visit(pet)
        else:
            self.pet, self.jump = pet, True

    jump = False

    def tick(self):
        if self.jump:
            self.jump = False
            self.script.close()              # lets a game tidy up after itself
            self.clear()
            self.event = self.flash = None
            self.script = self.visit(self.pet, stay=True)
        try:
            next(self.script)
            self.draw_confetti()
            self.bubble.step()
            return True
        except StopIteration:
            pass
        except Exception:
            import traceback
            traceback.print_exc()
        self.body.clear()
        self.clear()
        self.party = None
        self.frames.clear()                  # give the memory back between visits
        self.script = None
        self.schedule(self.gap())
        return False                         # nothing runs until the next visit

    def clear(self):
        """Put away everything but the pet."""
        for w in (self.extra, self.hoop, self.stage, self.second, self.sky):
            w.clear()
        self.bubble.hide()
        self.pal, self.lent = None, False

    now = staticmethod(datetime.now)

    def working(self):
        """Is it a weekday, within the hours chosen for work mode?"""
        now, work = self.now(), self.cfg["work"]
        return work["on"] and now.weekday() < 5 and work["from"] <= now.hour < work["to"]

    def gap(self):
        """Minutes until the next visit: longer during work, but not long past the end of it."""
        usual = self.cfg["minutes"]
        if not self.working():
            return usual
        now = self.now()
        left = self.cfg["work"]["to"] * 60 - now.hour * 60 - now.minute
        return min(max(WORK_GAP, usual), left + usual)

    def schedule(self, minutes):
        if self.timer:
            GLib.source_remove(self.timer)

        def due():
            self.timer = 0
            return self.remind()
        self.due_at = time.monotonic() + minutes * 60
        self.timer = GLib.timeout_add_seconds(max(1, int(minutes * 60)), due)

    def save(self):
        self.write(SETTINGS, self.cfg)

    @staticmethod
    def write(path, data):
        try:
            with open(path + ".tmp", "w") as f:
                json.dump(data, f, indent=2)
            os.replace(path + ".tmp", path)
        except OSError as e:
            print("couldn't save:", e)

    def outfit(self):
        """What pets are wearing now, or None."""
        if self.party:
            return "party"
        pick = self.cfg["outfit"]
        if pick == "season":
            return P.season(date.today().month, date.today().day)
        return pick if UNLOCKS.get(pick, math.inf) <= self.progress.hearts else None

    def earn(self, hearts=0, solved=0, breaks=0):
        """Add to the friendship totals, and mention it in the next bubble."""
        before = self.progress.level(self.pet)
        new = self.progress.add(hearts, solved, breaks, self.pet)
        level, days, news = self.progress.level(self.pet), self.progress.streak(), []
        if level > before:
            news.append(f"{P.PETS[self.pet]['name']} is your {LEVELS[level - 1][1].lower()} now!")
        if new:
            news.append(f"New outfit unlocked: {new.lower()}! Find it under Friends in settings.")
        if breaks and days in STREAKS and self.progress.today() == breaks:
            news.append(f"{days} days in a row with a break. That calls for confetti!")
            self.celebrate()
        if news:
            self.flash = " ".join(news)
        elif breaks:
            self.flash = f"{some(self.progress.today(), 'break')} today" + (f" · {days}-day streak" if days > 1 else "")
        elif solved:
            self.flash = f"{some(self.progress.solved, 'puzzle')} solved so far"

    party = None             # when a little party began, or None

    def celebrate(self):
        self.frames.clear()                  # everyone puts on a party hat
        self.party = time.monotonic()

    def sound(self):
        if self.cfg["sound"]:
            os.makedirs(SOUNDS, exist_ok=True)
            sounds.play(self.pet, SOUNDS)

    def is_saved(self, item):
        return any(i["title"] == item["title"] for i in self.saved)

    def toggle_saved(self, item):
        """Save an item, or forget it if it was saved. Returns whether it's saved now."""
        if self.is_saved(item):
            self.saved = [i for i in self.saved if i["title"] != item["title"]]
        else:
            self.saved.append({"when": time.strftime("%-d %b"), **item})
        self.write(SAVED, self.saved)
        return self.is_saved(item)

    def stop_learning(self, name):
        self.cfg["learn"] = [t for t in self.cfg["learn"] if t["name"] != name]
        self.feeds.learning = C.Learning(self.cfg["learn"])
        self.feeds.news = [i for i in self.feeds.news if not i[-1].startswith(name + " · ")]
        self.save()

    def topics_changed(self):
        self.save()
        self.feeds.refresh_topics()

    def show_library(self, page):
        self.library.open(page)

    def send(self, event):
        self.event = event

    def on_stage(self, _w, e):
        if e.button == 3:
            self.show_panel()
        elif e.button == 1 and e.type == Gdk.EventType.BUTTON_PRESS:
            self.send(("at", e.x_root, e.y_root))
        return True

    startled = 0             # when the pet was last surprised

    def on_point(self):
        """The mouse is on the pet. That surprises the red panda, and makes a turtle hide if you aren't friends yet."""
        jumpy = self.pet == "redpanda" or self.pet == "turtle" and not self.progress.level("turtle")
        if jumpy and not self.smart and self.startled < self.said:        # once per bubble
            self.startled = time.monotonic()

    def on_click(self, _w, e):
        if e.button == 3:
            self.show_panel()
        elif e.button == 1 and e.type == Gdk.EventType.BUTTON_PRESS:
            self.send("pet")
        return True

    # The ball: x is its middle, y its bottom edge, and speeds are in pixels a second.
    ball = None
    rim = None               # where the hoop is, while playing basketball

    def on_ball_grab(self, _w, e):
        if self.ball and not self.ball.get("locked") and e.button == 1 and e.type == Gdk.EventType.BUTTON_PRESS:
            b = self.ball
            b.update(held=True, moved=0, offset=(b["x"] - e.x_root, b["y"] - e.y_root),
                     trail=[(time.monotonic(), b["x"], b["y"])])
            self.send("grab")
        return True

    def on_ball_drag(self, _w, e):
        b = self.ball
        if b and b["held"]:
            ax, ay, aw, _ = self.area
            x = min(max(e.x_root + b["offset"][0], ax + BALL / 2), ax + aw - BALL / 2)
            low, high = b.get("reach", (ax, ax + aw))      # in basketball, stay behind the line
            x = min(max(x, low + BALL / 2), high - BALL / 2)
            y = min(max(e.y_root + b["offset"][1], ay + BALL), self.floor)
            b["moved"] += abs(x - b["x"]) + abs(y - b["y"])
            b.update(x=x, y=y)
            now = time.monotonic()
            b["trail"] = [p for p in b["trail"] if now - p[0] < 0.12] + [(now, x, y)]
        return True

    def on_ball_drop(self, _w, e):
        b = self.ball
        if b and b["held"] and e.button == 1:
            now = time.monotonic()
            recent = [p for p in b["trail"] if now - p[0] < 0.12]
            b["held"], b["vx"], b["vy"] = False, 0, 0
            if b["moved"] < 6 * S:            # just a click, so give it a little kick
                b.update(vx=random.choice((-1, 1)) * random.uniform(150, 380) * S, vy=-random.uniform(700, 950) * S)
            elif len(recent) > 1:
                (t0, x0, y0), top = recent[0], 1900 * S
                t = max(now - t0, 0.03)
                b["vx"] = max(-top, min(top, (b["x"] - x0) / t))
                b["vy"] = max(-top, min(top, (b["y"] - y0) / t))
        return True

    def on_bubble_click(self, _w, e):
        if e.button == 3:
            self.show_panel()
        elif e.button == 1:
            self.send("bubble")
        return True

    # ---- settings ----------------------------------------------------------
    def next_visit(self):
        """One line on what the pets are up to."""
        if self.script:
            return f"{P.PETS[self.pet]['name']} is visiting"
        if self.badge.pet:
            return f"{P.PETS[self.badge.pet]['name']} is waiting in the corner"
        left = max(1, math.ceil(((self.due_at or 0) - time.monotonic()) / 60))
        return ("Paused, back" if self.paused_until > time.monotonic() else "Next visit") + f" in {some(left, 'minute')}"

    @staticmethod
    def setting(title, note, *controls):
        """A row in the settings: what it is on the left, how to change it on the right."""
        row = styled(Gtk.Box(spacing=8 * S), "setting")
        words = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER)
        words.pack_start(make_label(title, "title"), False, False, 0)
        words.pack_start(make_label(note, "note", width=44), False, False, 0)
        row.pack_start(words, True, True, 0)
        for w in controls:
            w.set_valign(Gtk.Align.CENTER)
            row.pack_start(w, False, False, 0)
        return row

    @staticmethod
    def switch(get, flip):
        def show():
            pic.set_from_pixbuf(switch_picture(get(), C.GROUPS["Read"][0]).get_pixbuf())

        def clicked(_b):
            flip()
            show()
        pic, b = Gtk.Image(), styled(Gtk.Button(), "switch")
        b.set_can_focus(False)
        b.add(pic)
        b.connect("clicked", clicked)
        show()
        return b

    @staticmethod
    def hour(get, move, none=None):
        """An hour with − and + beside it. If none is given, that's what 0 is called."""
        def show():
            h = get()
            label.set_text(none if none and not h else f"{h % 12 or 12} {'am' if h % 24 < 12 else 'pm'}")

        def step(by):
            move(by)
            show()
        label, box = Gtk.Label(width_chars=7 if none else 5), styled(Gtk.Box(), "stepper")
        for w in (make_button("−", lambda: step(-1), "round"), label, make_button("+", lambda: step(1), "round")):
            box.pack_start(w, False, False, 0)
        show()
        return box

    def settings_rows(self):
        cfg, work, off = self.cfg, self.cfg["work"], self.cfg["off"]

        def reschedule():
            self.save()
            if self.script is None and not self.badge.pet and self.timer and self.paused_until < time.monotonic():
                self.schedule(self.gap())
            self.status.set_text(self.next_visit())

        def set_minutes(m):
            cfg["minutes"] = m
            show_minutes()
            reschedule()

        def show_minutes():
            for m, b in times.items():
                ctx = b.get_style_context()
                (ctx.add_class if m == cfg["minutes"] else ctx.remove_class)("on")

        def flip_work():
            work["on"] = not work["on"]
            reschedule()

        def move_work(end, by):
            new = {**work, end: work[end] + by}
            if 0 <= new["from"] < new["to"] <= 24:
                work.update(new)
                reschedule()

        def flip_brief():
            (off.remove if "brief" in off else off.append)("brief")
            self.save()

        def move_brief(by):
            new = min(max(cfg["brief"], EARLY - 1) + by, 23)
            cfg["brief"] = new if new >= EARLY else 0            # before the earliest hour comes "at login"
            self.save()

        def flip(name):
            cfg[name] = not cfg[name]
            self.save()

        def flip_sound():
            flip("sound")
            if self.pet:
                self.sound()
        times = {m: make_button(str(m), lambda m=m: set_minutes(m), "time") for m in (10, 20, 30, 60)}
        minutes = styled(Gtk.Box(), "stepper")
        for b in times.values():
            minutes.pack_start(b, False, False, 0)
        show_minutes()
        self.work_switch = self.switch(lambda: work["on"], flip_work)
        self.brief_switch = self.switch(lambda: "brief" not in off, flip_brief)
        self.alert_switch = self.switch(lambda: cfg["alerts"], lambda: flip("alerts"))
        self.sound_switch = self.switch(lambda: cfg["sound"], flip_sound)
        return (
            self.setting("Visits", "Minutes between them", minutes),
            self.setting("Work mode", "Weekdays: fewer visits, no games",
                         self.hour(lambda: work["from"], lambda by: move_work("from", by)), Gtk.Label(label="to"),
                         self.hour(lambda: work["to"], lambda by: move_work("to", by)), self.work_switch),
            self.setting("AI brief", "The day's top stories, on weekdays", self.hour(lambda: cfg["brief"], move_brief, "At login"), self.brief_switch),
            self.setting("Big news alerts", "Major AI news, twice a day at most", self.alert_switch),
            self.setting("Sounds", "A little hello from each pet", self.sound_switch))

    def kind_chips(self, number, name, kinds):
        """One group of things pets bring, each a chip to switch on or off."""
        off, chips = self.cfg["off"], {}

        def show():
            for kind, b in chips.items():
                ctx = b.get_style_context()
                (ctx.remove_class if kind in off else ctx.add_class)("on")

        def toggle(kind):
            if kind in off:
                off.remove(kind)
            elif any(k not in off for k in C.KINDS if k not in (kind, *C.TIMED)):      # always leave one on
                off.append(kind)
            show()
            self.save()
        box, side = Gtk.Box(spacing=12 * S), Gtk.Box()
        side.set_size_request(124 * S, -1)
        side.pack_start(styled(Gtk.Label(label=name, valign=Gtk.Align.START, margin_top=2 * S), "chip", f"g{number}"), False, False, 0)
        box.pack_start(side, False, False, 0)
        grid = Gtk.Grid(column_spacing=6 * S, row_spacing=6 * S, column_homogeneous=True)
        for n, kind in enumerate(kinds):
            chips[kind] = make_button(C.KINDS[kind], lambda k=kind: toggle(k), "kind", f"g{number}")
            chips[kind].set_hexpand(True)
            grid.attach(chips[kind], n % 4, n // 4, 1, 1)
        box.pack_start(grid, True, True, 0)
        show()
        return box

    def pause(self):
        self.library.hide()
        if self.script is None:
            self.badge.vanish()
            self.schedule(60)
            self.paused_until = time.monotonic() + 3600
        else:
            self.pausing = True
            self.send(BYE)

    def show_panel(self):
        """Open the settings, or close them if they're open."""
        if self.library.get_visible() and self.library.page == "settings":
            self.library.hide()
        else:
            self.library.open("settings")

    pausing = last = False
    last_kind = None
    started = False

    # ---- drawing -----------------------------------------------------------
    def picture(self, pose, flip=False, scale=1.0, pet=None):
        """The pet's current frame. Each movement is a loop, drawn once and then replayed."""
        loop, fps = P.LOOP[pose], {"walk": 30, "happy": 15}.get(pose, 10)
        count = round(loop * fps)
        n = int(time.monotonic() / loop % 1 * count)
        look = self.look(pose == "walk" and self.lid is not None) if self.smart else None
        if look and pose == "nap":
            look = look._replace(tie=None)
        pet = pet or self.pet
        if scale != 1.0 or pose in ("blink", "yawn"):        # rare, so not worth keeping
            return to_pixbuf(P.render(pet, round(SIZE * scale), pose, n * loop / count, self.outfit(), look, self.lent))
        k = (pet, pose, flip, n, look, self.lent)
        if k not in self.frames:
            pic = to_pixbuf(P.render(pet, round(SIZE), pose, n * loop / count, self.outfit(), look, self.lent))
            self.frames[k] = pic.flip(True) if flip else pic
        return self.frames[k]

    def draw(self, pose="sit", flip=False, scale=1.0, up=0):
        pic = self.picture(pose, flip, scale)
        if self.smart and self.lid is not None and pose != "nap":
            if pose == "walk":
                self.lid = 0                 # it's in the bag
            else:
                pic, up = self.at_desk(pic, round(FOOT * scale), round(up)), 0
        self.body.paint(pic, self.x - pic.get_width() / 2, self.floor - pic.get_height() + FOOT * scale - up)
        if self.pal:
            self.draw_pal(pose, flip, up)

    pal = None               # a second pet that came along

    def draw_pal(self, pose, flip, up):
        """The other pet, a step to the right. It blinks in its own time."""
        if pose not in ("walk", "happy"):
            pose = "blink" if (time.monotonic() + 1.6) % 4.3 < 0.15 else "sit"
        pic = self.picture(pose, flip, pet=self.pal)
        self.second.paint(pic, self.x + SIZE * 0.85 - pic.get_width() / 2, self.floor - pic.get_height() + FOOT - up)

    def draw_confetti(self):
        """The party popper beside the pet. It goes off once."""
        age = time.monotonic() - self.party if self.party else P.CONFETTI
        if age < P.CONFETTI:
            w, h = (round(SIZE * k) for k in P.PARTY)
            self.sky.paint(to_pixbuf(P.confetti(w, h, age)), self.x - w / 2, self.floor - h)
        elif self.sky.get_visible():
            self.sky.clear()

    # ---- work clothes ------------------------------------------------------
    smart = False                            # dressed for work?
    lid = None                               # how far the laptop is open, or None when it's put away
    lid_goal = 0

    def dress(self, kind):
        """Get ready for an activity: work clothes, and the laptop open, shut or put away."""
        self.smart = self.working() and kind != "day"
        self.lid_goal = 0 if kind in C.GROUPS["Rest"][1] else 1
        if kind in C.GROUPS["Play"][1]:
            self.lid = None
        elif self.lid is None:
            self.lid = 0

    def tired(self):
        """The last hour of the working day."""
        return self.now().hour >= self.cfg["work"]["to"] - 1

    def look(self, bag=False):
        outfit = self.outfit()
        tie = None if outfit == "scarf" else "open" if self.now().weekday() == 4 else "loose" if self.tired() else "neat"
        return office.Look(tie, self.pet in office.GLASSES and outfit != "shades", bag)

    def at_desk(self, pic, foot, up):
        """The pet's picture with its laptop in front. The pet may hop, but the desk stays put."""
        self.lid = min(1, self.lid + 0.2) if self.lid < self.lid_goal else max(self.lid_goal, self.lid - 0.2)
        # It types for a moment, then stops to read.
        t = time.monotonic() % 7
        beat = int(t * 5) % 4 if t < 2 and self.lid == 1 else 0
        hands = None if up else {1: (1, 0), 3: (0, 1)}.get(beat, (0, 0))
        k = ("desk", self.pet, round(self.lid, 1), hands)
        if k not in self.frames:
            self.frames[k] = to_pixbuf(office.desk(self.pet, SIZE, self.lid, hands))
        desk = self.frames[k]
        w, h = pic.get_width(), pic.get_height()
        room = max(up, 40 * S) if up else 0      # the same for the whole hop: resizing every frame could flicker
        both = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, True, 8, w, h + room)
        both.fill(0)
        pic.copy_area(0, 0, w, h, both, 0, room - up)
        x, y = (w - SIZE) // 2, h + room - foot - SIZE + round(FOOT)
        desk.composite(both, x, y, SIZE, min(SIZE, h + room - y), x, y, 1, 1, GdkPixbuf.InterpType.NEAREST, 255)
        return both

    def draw_ball(self, x, y, spin=0.0):
        n = int(spin / math.tau * 24) % 24
        k = ("basketball" if self.rim else "ball", n)
        if k not in self.frames:
            self.frames[k] = to_pixbuf((P.basketball if self.rim else P.ball)(BALL, n * math.tau / 24))
        self.extra.paint(self.frames[k], x - BALL / 2, y - BALL)

    def idle(self, happy=False):
        """One frame of sitting still, breathing and blinking."""
        self.frame += 1
        now = time.monotonic()
        if self.pet in ("redpanda", "turtle") and now - self.startled < STARTLED:
            self.draw("surprise" if self.pet == "redpanda" else "shell")
            return
        if self.frame % (2 if happy else 3) == 0 or not self.body.get_visible():
            t = time.monotonic() % 3.7
            sleepy = self.smart and time.monotonic() % 25 < 1.6 and self.tired()
            # Every third breath, some have a snack or tilt their head. Counting in whole loops makes it start smoothly.
            busy = (self.pet in P.HABITS and not self.smart and self.bubble.get_visible() and now - self.said > 2
                    and int(now / P.LOOP["habit"]) % 3 == 0)
            nap = self.pet == "cat" and self.bubble.get_visible() and time.monotonic() - self.said > NAP_AFTER
            self.draw("happy" if happy else "nap" if nap else "habit" if busy else "yawn" if sleepy else "blink" if t < 0.15 else "sit")

    said = 0                 # when the last bubble opened

    def say(self, kind, text, scale=1.0, **kw):
        self.event = None
        self.said = math.inf if kw.get("bar") else time.monotonic()        # no naps during a countdown
        if self.flash and not kw.get("bar"):
            kw["note"], self.flash = self.flash, None
        self.bubble.last = self.last
        self.bubble.fill(self.pet, kind, text, self.x, self.floor - SIZE * scale + 8 * S, **kw)

    # ---- movement (each of these is a script that yields once per frame) ---
    def walk(self, to, speed=150):
        step = speed * S / FPS
        while abs(self.x - to) > step:
            self.x += math.copysign(step, to - self.x)
            self.draw("walk", flip=to < self.x)
            yield
        self.x = to

    def hop(self, times=2):
        high = 52 if self.pet == "bunny" and not self.smart else 26
        for i in range(times * 10):
            self.draw("happy", up=abs(math.sin(i / 10 * math.pi)) * high * S)
            yield
        self.idle(True)

    def hearts(self, seconds=1.2):
        start = time.monotonic()
        while (t := time.monotonic() - start) < seconds:
            self.idle(True)
            size = round((18 + 12 * min(1, t * 4)) * S)
            if ("heart", size) not in self.frames:
                self.frames["heart", size] = to_pixbuf(P.heart(size))
            self.extra.paint(self.frames["heart", size], self.x + math.sin(t * 6) * 6 * S - size / 2,
                             self.floor - SIZE - (10 + t * 26) * S)
            yield
        self.extra.clear()

    def ask(self, kind, text, buttons=(), seconds=75, happy=False, **kw):
        """Show a bubble and return what the person did, or 'timeout'."""
        if self.pausing:
            return BYE
        self.say(kind, text, buttons=buttons, **kw)
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if self.event:
                ev, self.event = self.event, None
                return ev
            self.idle(happy)
            yield
        return "timeout"

    def read(self, kind, text, buttons=(), **kw):
        """Like ask, but keeps waiting if a plain click on the bubble means nothing."""
        while True:
            ev = yield from self.ask(kind, text, buttons, **kw)
            if ev != "bubble":
                return NEXT if ev == "pet" else ev

    # ---- a visit -----------------------------------------------------------
    def new_pet(self):
        self.frames.clear()
        if self.opts.pet and self.pet is None:
            self.pet = self.opts.pet
        else:
            self.pet = self.bag.pick("pet", [p for p in P.PETS if p not in (self.pet, self.pal)])

    def new_kind(self):
        if self.opts.kind:
            kind, self.opts.kind = self.opts.kind, None
            return kind
        if self.lesson_due():
            return "learn"
        on = [k for k in C.KINDS if k not in C.TIMED and not (self.pal and k in C.GROUPS["Play"][1])
              and C.OWNER.get(k, self.pet) == self.pet and k not in self.cfg["off"] and (k in WORK_KINDS or not self.working())]
        # AI news, AI articles and the person's own topics come up more often than the rest.
        loved = [k for k in ("ai", "news", "topics") if k in on and getattr(self.feeds, k) and k != self.last_kind]
        if loved and random.random() < 0.2 + 0.1 * len(loved):
            self.last_kind = random.choice(loved)
            return self.last_kind
        ready = [k for k in on if not (k == "news" and not self.feeds.news)
                 and not (k in ("ai", "topics") and not getattr(self.feeds, k))
                 and not (k == "today" and not self.feeds.today)
                 and not (k == "dyk" and not self.feeds.more("dyk"))]
        wise = [k for k in FACTS if k in ready and k != self.last_kind]
        if self.pet == "owl" and wise and random.random() < 0.6:
            self.last_kind = random.choice(wise)
            return self.last_kind
        self.last_kind = self.bag.pick("kind", ready or ["animal"])
        return self.last_kind

    def edge(self):
        ax, _, aw, _ = self.area
        return random.choice((ax - SIZE / 2, ax + aw + SIZE / 2))

    def visit(self, called=None, stay=False):
        ax, _, aw, _ = self.area
        if called:
            self.pet = called                # the one whose face was clicked
        elif self.opts.kind in C.OWNER and not self.opts.pet:
            self.pet = C.OWNER[self.opts.kind]
        else:
            self.new_pet()
        self.dress(self.opts.kind)
        corner = ax + aw + SIZE / 2          # come and go by the corner where the face waits
        play = self.opts.kind in C.GROUPS["Play"][1]
        if not stay:
            self.x = corner
            if self.opts.kind == "day" or not play and not self.smart and random.random() < TOGETHER:
                self.pal = random.choice([p for p in P.PETS if p != self.pet])
                self.flash = f"{P.PETS[self.pal]['name']} came along too!"
        if not stay or not ax + aw * 0.15 < self.x < ax + aw * 0.85:
            spot = ax + aw * random.uniform(0.3, 0.7)
            if self.pet in ENTRANCES and not (stay or play or self.smart or self.pal):
                yield from getattr(self, ENTRANCES[self.pet])(spot)
            else:
                yield from self.walk(spot, 300 if stay else 150)
        self.sound()
        items, leave = 0, False
        if not stay and self.opts.kind != "day":
            yield from self.greet()
            if not self.opts.kind and not self.smart and self.progress.next_gift(self.pet) and random.random() < GIFT:
                leave = (yield from self.do_gift("gift")) != NEXT
                self.bubble.hide()
        while not leave:
            items += 1
            self.last = self.working() and items >= WORK_ITEMS
            kind = self.new_kind()
            self.dress(kind)
            if self.pal and kind in C.GROUPS["Play"][1]:
                self.pal = None              # games need the room
                self.second.clear()
            result = yield from getattr(self, "do_" + kind)(kind)
            self.bubble.hide()
            self.extra.clear()
            if result != NEXT or self.last:
                break
            # A different pet takes over: this one jumps, and the new one lands.
            for i in range(12):
                if i == 6:
                    self.new_pet()
                    self.sound()
                self.draw("happy", up=math.sin(i / 11 * math.pi) * 40 * S)
                yield
        self.hoop.clear()
        yield from self.walk(corner, 190)
        if self.pausing:
            self.pausing = False
            self.paused_until = time.monotonic() + 3600
            GLib.idle_add(lambda: self.schedule(60) and False)

    # ---- friendship --------------------------------------------------------
    def greet(self):
        """Friends are happy to see you, and good friends show off a trick. At work a hop will do."""
        level = self.progress.level(self.pet)
        if level > 1 and not self.smart:
            yield from getattr(self, "trick_" + TRICKS[self.pet])()
        elif level:
            yield from self.hop(1)

    def turned(self, angle, dx=0, up=0):
        """Draw the pet turned around its middle, on a canvas with room for that."""
        room = SIZE // 4
        big = P.Image.new("RGBA", (SIZE + 2 * room,) * 2)
        big.paste(P.render(self.pet, SIZE, "happy", 0, self.outfit()), (room, room))
        pic = to_pixbuf(big.rotate(-angle, P.Image.BICUBIC, center=(room + SIZE / 2, room + SIZE * 0.6)))
        self.body.paint(pic, self.x + dx - pic.get_width() / 2, self.floor - SIZE + FOOT - room - up)

    def trick_flip(self):
        for i in range(19):
            self.turned(-20 * i, up=math.sin(i / 18 * math.pi) * 70 * S)
            yield

    def trick_roll(self):
        for i in range(37):
            k = math.sin(i / 36 * math.pi)       # to the right and back again
            self.turned(360 * k, dx=k * SIZE * 0.9)
            yield

    def trick_spin(self):
        pic = self.picture("happy")
        for i in range(25):
            turn = math.cos(i / 24 * 2 * math.tau)
            w = max(4, round(pic.get_width() * abs(turn)))
            thin = pic.scale_simple(w, pic.get_height(), GdkPixbuf.InterpType.BILINEAR)
            self.body.paint(thin if turn > 0 else thin.flip(True), self.x - w / 2,
                            self.floor - pic.get_height() + FOOT - math.sin(i / 24 * math.pi) * 30 * S)
            yield

    def do_gift(self, kind):
        icon, name = self.progress.next_gift(self.pet)
        self.progress.take_gift(self.pet)
        yield from self.hop(1)
        ev = yield from self.read(kind, f"I brought you {name}. It's on your Friends page now.", [("thanks", "Thank you!")],
                                  head=f"{icon}  For you!", happy=True)
        return NEXT if ev == "thanks" else ev

    def fetch_in(self, spot):
        """The dog's way in: a ball rolls past, and it runs after it and brings it back."""
        far, ball, began = spot - 170 * S, self.x - SIZE * 0.6, time.monotonic()
        start = ball
        while ball > far + 1 or self.x > far + SIZE * 0.4:
            t = min(1, (time.monotonic() - began) / 1.8)
            ball = start + (far - start) * (1 - (1 - t) ** 2)
            bounce = abs(math.cos(t * 9)) * (1 - t) * 60 * S
            self.draw_ball(ball, self.floor - bounce, ball / (BALL / 2))
            if self.x > far + SIZE * 0.4:
                self.x = max(far + SIZE * 0.4, self.x - 430 * S / FPS)
                self.draw("walk", flip=True)
            else:
                self.idle(True)
            yield
        for _ in self.walk(spot, 260):
            self.draw_ball(self.x + SIZE * 0.4, self.floor - abs(math.sin(time.monotonic() * 9)) * SIZE * 0.2, time.monotonic() * 4)
            yield
        self.draw_ball(spot + SIZE * 0.62, self.floor)
        self.flash = self.flash or "Look, I brought my ball!"

    def peek_in(self, spot):
        """The fox looks around the corner first."""
        away, look, began = self.x, self.area[0] + self.area[2] - SIZE * 0.05, time.monotonic()
        while (t := time.monotonic() - began) < 1.5:
            k = min(1, t / 0.25, (1.5 - t) / 0.2)
            self.x = away + (look - away) * k
            self.draw("blink" if 0.6 < t < 0.75 else "sit")
            yield
        self.x = away
        yield from self.walk(spot, 230)

    def slide_in(self, spot):
        """The penguin takes a run-up out of sight, and comes in on its belly."""
        away, began, takes = self.x, time.monotonic(), 2.4
        while (t := (time.monotonic() - began) / takes) < 1:
            self.x = spot + (away - spot) * (1 - t) ** 2.2
            self.draw("slide", flip=True)
            yield
        self.x = spot
        yield from self.hop(1)

    def leap_in(self, spot):
        """The frog takes a few huge leaps, and the bunny many bouncy ones."""
        far, high = (260, 120) if self.pet == "frog" else (130, 60)
        away = self.x
        leaps = max(2, round(abs(away - spot) / (far * S)))
        for i in range(leaps):
            for n in range(13):
                k = n / 12
                self.x = away + (spot - away) * (i + k) / leaps
                self.draw("walk", flip=True, up=math.sin(k * math.pi) * high * S)
                yield
            for _ in range(5 if self.pet == "frog" else 0):          # a breath before the next one
                self.idle()
                yield
        self.x = spot

    # ---- special days ------------------------------------------------------
    def do_day(self, kind):
        day = self.special()
        if not day:                          # the day ended while the pet was waiting
            return (yield from self.do_animal("animal"))
        self.bag.note("days", day[1])
        self.celebrate()
        yield from self.hop(3)
        if day[0] == "birthday":
            head, text = "Happy birthday!", "Today is all about you. We hope there's cake."
        else:
            head = f"Happy {self.now().year}!"
            text = "We hope your new year is full of good things, and a few more breaks."
        return (yield from self.read(kind, text, head=head, happy=True))

    # ---- things to read ----------------------------------------------------
    def link(self, kind, item, head=None, setup=None, opened=None):
        text, url, *by = item
        site = urlparse(url).netloc.removeprefix("www.") if url else None
        if kind == "today":
            head, text = text.split(": ", 1)
        save = dict(kind=kind, title=f"{head}: {text}" if head else text, url=url)
        while True:
            ev = yield from self.ask(kind, text, [("open", "Read it")] if url else [], head=head, note=by[0] if by else site, save=save,
                                     setup=setup)
            if ev in ("open", "bubble") and url:
                if opened:
                    opened()
                open_link(url)
                return BYE
            if ev != "bubble":
                return NEXT if ev == "pet" else ev

    def fact(self, kind, text):
        return (yield from self.read(kind, text, save=dict(kind=kind, title=text)))

    def do_topics(self, kind):
        if self.feeds.topics:
            return (yield from self.link(kind, self.bag.pick(kind, self.feeds.topics)))
        text = ("I couldn't find news on your topics just now." if self.cfg["topics"]
                else "Tell me what you're into, and I'll bring you news about it.")
        ev = yield from self.read(kind, text, [("topics", "Choose topics")])
        if ev == "topics":
            self.show_library("topics")
            return BYE
        return ev

    def do_news(self, kind):
        if not self.feeds.news:
            return (yield from self.read(kind, "I couldn't fetch any articles. Maybe we're offline?"))
        return (yield from self.link(kind, self.bag.pick(kind, *self.reading_order())))

    def reading_order(self):
        """Articles in lists, best first: what the person is learning, then exact AI topics, then AI in general."""
        names, by_topic = random.sample(self.feeds.learning.names, len(self.feeds.learning.names)), {}
        for i in self.feeds.news:
            by_topic.setdefault(i[-1].split(" · ")[0], []).append(i)
        out = []
        for name in names:                   # in a random order, so every topic gets its turn
            mine = by_topic.pop(name, [])
            out += [[i for i in mine if not i[-1].endswith(C.MEDIUM)], [i for i in mine if i[-1].endswith(C.MEDIUM)]]
        rest = by_topic.pop("AI", [])
        return out + [[i for items in by_topic.values() for i in items], rest]

    def do_ai(self, kind):
        if not self.feeds.ai:
            return (yield from self.read(kind, "I couldn't fetch the AI news. Maybe we're offline?"))
        # The best unseen story, or an old one once everything has been seen.
        story = next(iter(self.fresh_ai()), None) or self.bag.pick(kind, self.feeds.ai)
        self.told(story)
        return (yield from self.link(kind, (story.title, story.link, story.note())))

    def do_alert(self, _kind):
        story = self.big_news()
        if not story:                        # it went stale while waiting in the corner
            return (yield from self.do_ai("ai"))
        self.told(story)
        self.alerted()
        return (yield from self.link("ai", (story.title, story.link, "Big news · " + story.note())))

    def brief(self):
        """The stories for a brief: the best new ones, with at most two from the same place."""
        window = 3 if self.now().weekday() == 0 else 1
        out = []
        for s in sorted(self.fresh_ai(), key=lambda s: (s.age() > window, s.rank()[1:])):
            if s.age() < 4 and sum(o.by == s.by for o in out) < 2:
                out.append(s)
        return out[:5], window

    def do_brief(self, kind):
        """The day's top AI stories in one bubble, which stays open while you read them."""
        if not self.feeds.ai:
            return (yield from self.read(kind, "I couldn't fetch the AI news. Maybe we're offline?"))
        stories, window = self.brief()
        tools = [t for t in self.feeds.releases if not self.bag.seen("tools", t.title)]
        self.bag.note("brief", self.now().date().isoformat())
        if not stories and not tools:
            return (yield from self.read(kind, "You've seen all of today's AI news. Nicely done!"))
        self.told(*stories)
        self.bag.note("tools", *(t.title for t in tools))
        since = "since Friday" if window == 3 else "since yesterday"
        lately = any(s.age() > window for s in stories)
        return (yield from self.headlines(kind, "Top stories " + ("from the last few days" if lately else since), stories + tools))

    def do_week(self, kind):
        """The week's biggest AI stories, also those you've seen before."""
        stories = C.top_of_week(self.feeds.week)
        if not stories:
            return (yield from self.read(kind, "I couldn't fetch the AI news. Maybe we're offline?"))
        if self.week_due():
            self.bag.note("week", self.now().date().isoformat())
        self.told(*stories)
        return (yield from self.headlines(kind, "The biggest AI stories this week", stories))

    def headlines(self, kind, head, stories):
        """A list of stories that stays open while you read them."""
        self.say(kind, None, head=head, picks=[(i, f"{s.title}\n{s.note()}") for i, s in enumerate(stories)])
        end = time.monotonic() + 300
        while time.monotonic() < end:
            ev, self.event = self.event, None
            if isinstance(ev, int):
                open_link(stories[ev].link)
                end = time.monotonic() + 300
            elif ev and ev != "bubble":
                return NEXT if ev == "pet" else ev
            self.idle()
            yield
        return "timeout"

    # ---- the learning path -------------------------------------------------
    def lesson_articles(self):
        """Unread articles for each learning topic, as {topic: [edited sites first, then Medium pages]}."""
        out = {}
        for i in self.feeds.news:
            name = i[-1].split(" · ")[0]
            if name in self.feeds.learning.names and not self.bag.seen("news", i):
                out.setdefault(name, ([], []))[i[-1].endswith(C.MEDIUM)].append(i)
        return out

    def lesson_due(self):
        """Is there a lesson or a question to give today?"""
        if "learn" in self.cfg["off"] or not self.feeds.learning.names:
            return False
        day = self.now().date().isoformat()
        return bool(self.lessons.question_due(day)) or self.lessons.shown != day and bool(self.lesson_articles())

    def do_learn(self, kind):
        """Yesterday's question first, then today's article. After that, extra questions if you ask for more."""
        path, day, names = self.lessons, self.now().date().isoformat(), self.feeds.learning.names
        if not names:
            return (yield from self.read(kind, "Add learning topics to settings.json, and I'll bring you a short lesson every day."))
        due, articles = path.question_due(day), self.lesson_articles()
        new = path.shown != day and articles
        topic = due or (None if new else path.practice(names))
        if topic:
            def answered(won):
                path.asked = day
                path.answered(topic, won, due)
            q, right, wrong, why = self.bag.pick("learn " + topic, path.questions[topic])
            options = random.sample([right, *wrong], len(wrong) + 1)
            ev = yield from self.quiz(kind, q, options, options.index(right), why or None, about=topic, answered=answered,
                                      then=[("lesson", "Today's lesson")] if new else [])
            if ev != "timeout" and path.asked != day:
                path.asked = day             # skipped, so don't ask again today
                path.save()
            if ev != "lesson":
                return ev
            self.bubble.hide()
            yield from self.hop(1)
        if not new:
            return (yield from self.read(kind, "That was today's lesson. See you tomorrow!" if path.shown == day
                                         else "I couldn't find a new article on your topics just now."))
        topic = path.next_topic([n for n in names if n in articles])
        article = self.bag.pick("news", *articles[topic])
        ev = yield from self.link(kind, article, setup=f"Today's lesson: {topic}", opened=lambda: path.read(topic, day))
        if ev != "timeout":
            path.shown = day
            path.save()
        return ev

    def do_today(self, kind):
        if not self.feeds.today:
            return (yield from self.read(kind, "I couldn't look up today's history. Maybe we're offline?"))
        return (yield from self.link(kind, self.bag.pick(kind, self.feeds.today)))

    def do_animal(self, kind):
        online = self.feeds.more("meet " + self.pet) + self.feeds.more(self.pet)
        item = self.bag.pick(self.pet, online, C.ANIMAL[self.pet])
        if isinstance(item, str):
            return (yield from self.fact(kind, item))
        name, text, url = item
        return (yield from self.link(kind, (text, url), head=name))

    def do_dyk(self, kind):
        facts = self.feeds.more("dyk")
        if not facts:
            return (yield from self.read(kind, "I couldn't look that up. Maybe we're offline?"))
        return (yield from self.fact(kind, self.bag.pick(kind, facts)))

    def do_science(self, kind):
        item = self.bag.pick(kind, self.feeds.more("science"), C.SCIENCE)
        if isinstance(item, str):
            return (yield from self.fact(kind, item))
        return (yield from self.link(kind, item))

    def do_word(self, kind):
        word, meaning = self.bag.pick(kind, self.feeds.more("words"), C.WORDS)
        return (yield from self.read(kind, meaning, head=word, save=dict(kind=kind, title=word, text=meaning)))

    # ---- questions ---------------------------------------------------------
    def reveal(self, kind, question, answer, button, look=None, puzzle=True, ask=None, hint=None):
        buttons = [("show", button)]
        ev = yield from self.read(kind, question, buttons + ([("hint", "Hint")] if hint else []), text_class=look, setup=ask)
        if ev == "hint":
            ev = yield from self.read(kind, question, buttons, text_class=look, setup=ask, note=hint)
        if ev != "show":
            return ev
        self.bubble.hide()
        yield from self.hop(1)
        setup = None if look else question
        ev = yield from self.read(kind, None, [("solved", "I got it!")] if puzzle else [], head=answer, setup=setup, happy=True)
        if ev != "solved":
            return ev
        self.earn(solved=1, hearts=1)
        self.bubble.hide()
        yield from self.hop(2)
        return (yield from self.read(kind, "You're good at this.", head="Clever!", happy=True))

    def do_riddle(self, kind):
        q, a = self.bag.pick(kind, self.feeds.more("riddles"), C.RIDDLES)
        return (yield from self.reveal(kind, q, a, "Show answer"))

    def do_joke(self, kind):
        q, a = self.bag.pick(kind, self.feeds.more("joke"), C.JOKES)
        return (yield from self.reveal(kind, q, a, "Go on...", puzzle=False))

    def do_emoji(self, kind):
        q, a = self.bag.pick(kind, C.EMOJI)
        return (yield from self.reveal(kind, q, a, "Show answer", look="emoji"))

    def do_scramble(self, kind):
        word, hint = self.bag.pick(kind, puzzles.WORDS)
        return (yield from self.reveal(kind, puzzles.scramble(word), word.capitalize(), "Show answer", look="big",
                                       ask="Which word is this?", hint=hint))

    def do_number(self, kind):
        row, options, right, why = self.bag.pick(kind, [puzzles.pattern() for _ in range(12)])
        return (yield from self.quiz(kind, row + ", ?", options, right, why, look="big"))

    def do_odd(self, kind):
        _, options, right, why = self.bag.pick(kind, *puzzles.odd_ones())
        return (yield from self.quiz(kind, "Which one doesn't belong?", options, right, why))

    def do_truth(self, kind):
        q, true, *why = self.bag.pick(kind, self.feeds.more("truth"), C.TRUTH)
        return (yield from self.quiz(kind, q, ["True", "False"], 0 if true else 1, *why))

    def do_trivia(self, kind):
        return (yield from self.quiz(kind, *self.bag.pick(kind, self.feeds.more("trivia"), C.TRIVIA)))

    def quiz(self, kind, q, options, right, why=None, look=None, about=None, then=(), answered=None):
        """Ask a question with a few answers to pick from, then show which was right, and why."""
        ev = yield from self.read(kind, q, picks=[(f"opt{i}", o) for i, o in enumerate(options)], text_class=look, setup=about)
        if ev in (NEXT, BYE, "timeout"):
            return ev
        self.bubble.hide()
        won = ev == f"opt{right}"
        if answered:
            answered(won)
        if won:
            self.earn(solved=1, hearts=1)
            yield from self.hop(2)
        marked = [(None, f"✓  {o}" if i == right else o,
                   "right" if i == right else "wrong" if ev == f"opt{i}" else "plain")
                  for i, o in enumerate(options)]
        return (yield from self.read(kind, why or q, then, head="Yes, you got it!" if won else "So close!", setup=q if why else None,
                                     picks=marked, happy=won))

    def do_rather(self, kind):
        a, b, *votes = self.bag.pick(kind, self.feeds.more("votes"), C.RATHER)
        ev = yield from self.read(kind, "Would you rather...", picks=[("a", a), ("b", b)])
        if ev not in ("a", "b"):
            return ev
        self.bubble.hide()
        yield from self.hop(1)
        line = random.choice(("Bold choice. I respect it.", "Same! We'd get along.",
                              "Interesting... I'd pick the other one.", "I knew you'd say that."))
        if votes:
            share = votes[0] if ev == "a" else 100 - votes[0]
            line = f"{share}% agree with you" + (". Popular choice!" if share >= 65 else ". Rare taste!" if share <= 35 else "!")
        return (yield from self.read(kind, "You picked: " + (a if ev == "a" else b), head=line, happy=True))

    # ---- rest --------------------------------------------------------------
    def do_breathe(self, kind):
        ev = yield from self.read(kind, "Want to breathe with me for 30 seconds?", [("go", "Let's go")])
        if ev != "go":
            return ev
        big, total, began = 1.35, 32, time.monotonic()
        self.say(kind, "Slow and easy.", scale=big, head="Breathe in", bar=True, more=False)
        while (t := time.monotonic() - began) < total:
            if self.event == BYE:
                return BYE
            size = 1 + (big - 1) * (1 - math.cos(t / 4 * math.pi)) / 2     # 4 seconds each way
            words = "Breathe in" if t % 8 < 4 else "Breathe out"
            if self.bubble.head.get_text() != words:
                self.bubble.head.set_text(words)
            self.bubble.progress(t / total)
            self.draw("blink", scale=size)
            yield
        self.bubble.hide()
        self.earn(breaks=1, hearts=1)
        return (yield from self.read(kind, "That was nice.", head="Lovely.", happy=True))

    def countdown(self, kind, text, seconds):
        self.say(kind, text, head=str(seconds), bar=True, more=False)
        began = time.monotonic()
        while (t := time.monotonic() - began) < seconds:
            if self.event == BYE:
                return BYE
            left = str(math.ceil(seconds - t))
            if self.bubble.head.get_text() != left:
                self.bubble.head.set_text(left)
            self.bubble.progress(t / seconds)
            self.idle()
            yield
        return "done"

    def do_eyes(self, kind):
        ev = yield from self.read(kind, "Eye break? Find something far away to look at. I'll count.", [("go", "Start")])
        if ev != "go":
            return ev
        if (yield from self.countdown(kind, "Look far away, and blink a little.", 20)) == BYE:
            return BYE
        self.bubble.hide()
        self.earn(breaks=1, hearts=1)
        yield from self.hop(2)          # movement you'll notice from the corner of your eye
        return (yield from self.read(kind, "Your eyes say thanks.", head="Welcome back!", happy=True))

    def do_stretch(self, kind):
        ev = yield from self.read(kind, self.bag.pick(kind, C.STRETCH), [("did", "Did it!")])
        return (yield from self.praise(kind, ev))

    def do_water(self, kind):
        ev = yield from self.read(kind, self.bag.pick(kind, C.WATER), [("did", "Had a sip")])
        return (yield from self.praise(kind, ev))

    def praise(self, kind, ev):
        if ev != "did":
            return ev
        self.earn(breaks=1, hearts=1)
        self.bubble.hide()
        yield from self.hop(2)
        return (yield from self.read(kind, "Back to it whenever you like.", head="Proud of you!", happy=True, seconds=20))

    # ---- play --------------------------------------------------------------
    def do_catch(self, kind):
        """Fling the ball with the mouse. The pet chases it, and you can steal it back."""
        ax, _, aw, _ = self.area
        home, catches, in_air = self.x, 0, 0
        text = "Let's play! Drag the ball and fling it, and I'll catch it."
        try:
            while True:
                side = 1 if home < ax + aw / 2 else -1
                self.ball = b = dict(x=home + side * SIZE * 0.62, y=self.floor, vx=0, vy=0, held=False,
                                     moved=0, trail=[], offset=(0, 0))
                self.draw_ball(b["x"], b["y"])
                self.extra.get_window().set_cursor(Gdk.Cursor.new_from_name(self.extra.get_display(), "grab"))
                while True:
                    score = "1 catch" if catches == 1 else f"{catches} catches"
                    score += f" · {in_air} in the air" if in_air else ""
                    ev = yield from self.ask(kind, text, [("throw", "Throw it for me")], happy=catches > 0,
                                             note=score if catches else None)
                    if ev not in ("pet", "bubble"):
                        break
                    self.bubble.hide()
                    yield from self.hop(1)
                if ev not in ("grab", "throw"):
                    return ev
                self.bubble.hide()
                if ev == "throw":
                    b.update(vx=side * random.uniform(500, 1100) * S, vy=-random.uniform(700, 1100) * S)
                high = yield from self.chase(b)
                catches += 1
                in_air += high
                self.earn(hearts=2 if high else 1)
                self.sound()
                side = 1 if home > self.x else -1
                for _ in self.walk(home, 300):         # carry it back
                    self.draw_ball(self.x + side * SIZE * 0.24, self.floor - SIZE * 0.2)
                    yield
                text = random.choice(("Caught it in the air! Did you see that?", "What a jump! Again!") if high else
                                     ("Got it! Again?", "Again, again!", "Too easy. Throw it harder!",
                                      "Try to steal it from me next time!"))
        finally:
            self.ball = None
            self.extra.clear()

    def fly(self, b):
        """Move the ball by one frame. Returns "score" if it drops through the hoop, "floor" if it lands."""
        ax, ay, aw, _ = self.area
        left, right, r = ax + BALL / 2, ax + aw - BALL / 2, BALL / 2
        dt, event = 1 / FPS, None
        steps = 4                                      # small steps, so fast balls can't skip the rim
        for _ in range(steps):
            d = dt / steps
            was = b["y"] - r
            b["x"] += b["vx"] * d
            b["y"] += b["vy"] * d + GRAVITY * d * d / 2
            b["vy"] += GRAVITY * d
            if self.rim:
                h, mid = self.rim, b["y"] - r
                if was < h["y"] <= mid and h["low"] + r * 0.45 < b["x"] < h["high"] - r * 0.2:
                    event = "score"
                    b["vx"] *= 0.25
                    b["vy"] *= 0.45
                gap = (b["x"] + r * h["side"] - h["board"]) * h["side"]
                if gap > 0 and h["top"] < mid < h["bottom"] and b["vx"] * h["side"] > 0:
                    b["x"] -= gap * h["side"]          # off the backboard
                    b["vx"] *= -0.5
                dx, dy = b["x"] - h["tip"], mid - h["y"]
                away = math.hypot(dx, dy)
                into = (b["vx"] * dx + b["vy"] * dy) / away if away else 0
                if 0 < away < r and into < 0 and event != "score":     # off the front of the rim
                    b["vx"] -= 1.55 * into * dx / away
                    b["vy"] -= 1.55 * into * dy / away
            if not left <= b["x"] <= right:
                b["x"] = min(max(b["x"], left), right)
                b["vx"] *= -0.75
            if b["y"] < ay + BALL:
                b["y"], b["vy"] = ay + BALL, abs(b["vy"]) * 0.5
            if b["y"] >= self.floor and b["vy"] >= 0:
                b["y"] = self.floor
                hard = b["vy"] > 160 * S
                b["vy"] = -b["vy"] * 0.66 if hard else 0
                b["vx"] *= 0.86 if hard else 0.99
                event = event or "floor"
        return event

    # ---- basketball ----------------------------------------------------------
    def aim(self, b, lift=130):
        """The speed that would send the ball from where it is right through the hoop."""
        h = self.rim
        mid = b["y"] - BALL / 2
        peak = min(mid, h["y"]) - lift * S
        up = math.sqrt(2 * GRAVITY * (mid - peak))
        seconds = up / GRAVITY + math.sqrt(2 * (h["y"] - peak) / GRAVITY)
        return ((h["low"] + h["high"]) / 2 - b["x"]) / seconds, -up

    def help_aim(self, b):
        """Nudge a throw that's roughly on target, since flinging with a mouse is hard."""
        h = self.rim
        mid, middle = b["y"] - BALL / 2, (h["low"] + h["high"]) / 2
        under = b["vy"] ** 2 - 2 * GRAVITY * (mid - h["y"])
        if b["vy"] >= 0 or under <= 0:
            return                                     # too weak to get up there
        seconds = (-b["vy"] + math.sqrt(under)) / GRAVITY
        miss = b["x"] + b["vx"] * seconds - middle
        if abs(miss) < 170 * S:
            b["vx"] -= miss * 0.75 / seconds

    def shot(self, b):
        """Follow a shot until it scores or lands. Returns whether it went in."""
        b["locked"], spin, went_in = True, 0.0, False
        for _ in range(FPS * 8):
            event = self.fly(b)
            spin += b["vx"] / FPS / (BALL / 2)
            self.draw_ball(b["x"], b["y"], spin)
            self.idle(went_in)
            yield
            if event == "score":
                went_in, scored_at = True, time.monotonic()
            if went_in:
                t = time.monotonic() - scored_at
                self.draw_hoop(math.sin(t * 16) * max(0, 1 - t * 1.6))
            if event == "floor":
                break
        self.draw_hoop(0)
        b["locked"] = False
        return went_in

    def draw_hoop(self, sway):
        k = ("hoop", round(sway * 6))
        if k not in self.frames:
            pic = to_pixbuf(P.hoop(S, k[1] / 6))
            self.frames[k] = pic if self.rim["side"] > 0 else pic.flip(True)
        self.hoop.paint(self.frames[k], self.rim["x"], self.rim["y"] - P.HOOP["rim_y"] * S)

    def do_hoops(self, kind):
        """First to three. You fling the ball at the hoop, then the pet takes its turn."""
        ax, _, aw, ah = self.area
        side, h = (1 if self.x < ax + aw / 2 else -1), P.HOOP
        x = ax + aw - h["w"] * S if side > 0 else ax

        def across(v):                                 # hoop units to screen, mirrored on the left
            return x + (v if side > 0 else h["w"] - v) * S
        y = self.floor - min(400 * S, ah * 0.48)
        ends = sorted((across(h["rim_left"]), across(h["board"])))
        self.rim = dict(side=side, x=x, y=y, low=ends[0], high=ends[1], tip=across(h["rim_left"]),
                        board=across(h["board"]), top=y - (h["rim_y"] - h["board_top"]) * S,
                        bottom=y + (h["board_bottom"] - h["rim_y"]) * S)
        name, you, me = P.PETS[self.pet]["name"], 0, 0
        try:
            self.frames.clear()
            self.draw_hoop(0)
            spot = ax + aw * (0.42 if side > 0 else 0.58)
            yield from self.walk(spot)
            head, text = "First to 3 wins!", "Drag the ball and fling it into the hoop."
            while True:
                b = self.ball = dict(x=spot + side * SIZE * 0.6, y=self.floor, vx=0, vy=0, held=False, moved=0,
                                     trail=[], offset=(0, 0), locked=False,
                                     reach=(ax, ax + aw * 0.68) if side > 0 else (ax + aw * 0.32, ax + aw))
                self.draw_ball(b["x"], b["y"])
                self.extra.get_window().set_cursor(Gdk.Cursor.new_from_name(self.extra.get_display(), "grab"))
                self.hoop.get_window().raise_()        # so the ball drops behind the net
                while True:
                    ev = yield from self.ask(kind, text, [("shoot", "Shoot for me")], head=head,
                                             note=f"You {you} · {name} {me}")
                    if ev not in ("pet", "bubble"):
                        break
                    self.bubble.hide()
                    yield from self.hop(1)
                if ev not in ("grab", "shoot"):
                    return ev
                self.bubble.hide()
                if ev == "shoot":
                    b["vx"], b["vy"] = self.aim(b)
                    b["vx"] *= random.uniform(0.86, 1.14)
                else:
                    while b["held"]:
                        self.draw_ball(b["x"], b["y"])
                        self.idle(True)
                        if time.monotonic() - b["trail"][-1][0] > 15:
                            b["held"] = False
                        yield
                    self.help_aim(b)
                yours = yield from self.shot(b)
                if yours:
                    you += 1
                    self.earn(hearts=1)
                    yield from self.hop(1)
                mine = False
                if you < 3:
                    yield from self.fetch(b, spot, side)
                    self.sound()
                    for i in range(8):                 # wind up, then shoot
                        self.draw("happy", up=math.sin(i / 7 * math.pi) * 30 * S)
                        self.draw_ball(self.x + side * SIZE * 0.2, self.floor - SIZE * (0.4 + i * 0.06))
                        yield
                    b.update(x=self.x + side * SIZE * 0.2, y=self.floor - SIZE * 0.85)
                    b["vx"], b["vy"] = self.aim(b, random.uniform(105, 150))
                    if random.random() > 0.5:
                        b["vx"] *= random.choice((0.86, 0.9, 1.1, 1.14))
                    mine = yield from self.shot(b)
                    if mine:
                        me += 1
                        yield from self.hop(2)
                if you == 3 or me == 3:
                    self.extra.clear()
                    self.ball = None
                    if you == 3:
                        self.earn(hearts=2)
                    yield from self.hop(2)
                    ev = yield from self.read(kind, f"Final score: you {you}, {name} {me}.", [("again", "Rematch")],
                                              head="You win! 🏆" if you == 3 else f"{name} wins! 🏀", happy=True)
                    if ev != "again":
                        return ev
                    self.bubble.hide()
                    you = me = 0
                    head, text = "Rematch!", "Your shot first."
                    continue
                yield from self.fetch(b, spot, side)
                head = {(True, True): "We both scored!", (True, False): "Swish! Nice shot!",
                        (False, True): "I scored!", (False, False): "We both missed!"}[yours, mine]
                text = "Your turn."
        finally:
            self.ball = self.rim = None
            self.extra.clear()
            self.hoop.clear()
            self.frames.clear()

    def fetch(self, b, spot, side):
        """Get the rebound and dribble it back."""
        yield from self.chase(b)
        b["locked"] = True
        for _ in self.walk(spot, 400):
            way = 1 if spot > self.x else -1
            self.draw_ball(self.x + way * SIZE * 0.36,
                           self.floor - abs(math.sin(time.monotonic() * 9)) * SIZE * 0.34, time.monotonic() * 4)
            yield
        b["locked"] = False

    def chase(self, b):
        """Move the ball and the pet until the pet has it. Returns whether it was caught in the air."""
        ax, _, aw, _ = self.area
        spin, free, stuck = 0.0, 0.0, time.monotonic()
        dt = 1 / FPS
        while True:
            if b["held"]:
                free = 0.0
                if b["trail"] and time.monotonic() - b["trail"][-1][0] > 15:
                    b["held"] = False                  # never let go: treat it as dropped
            else:
                free += dt
                self.fly(b)
                spin += b["vx"] * dt / (BALL / 2)
            self.draw_ball(b["x"], b["y"], spin)
            gap, height = b["x"] - self.x, self.floor - b["y"]
            near = abs(gap) < SIZE * 0.32
            if free > 0.45 and near and height < SIZE * 1.05:
                if height < SIZE * 0.3:
                    return False
                for i in range(1, 9):                  # leap up and take it on the way
                    up = math.sin(i / 8 * math.pi) * height * 0.7
                    self.draw("happy", up=up)
                    self.draw_ball(self.x, self.floor - up - SIZE * 0.3, spin)
                    yield
                return True
            # Watch while it's held, and run once it's flying. Tired pets get faster, so it always ends.
            pace = min(620, 330 + 12 * (time.monotonic() - stuck)) * S * dt
            if b["held"] or free < 0.2 or abs(gap) <= pace:
                self.idle(True)
            else:
                self.x += math.copysign(pace, gap)
                self.x = min(max(self.x, ax + SIZE * 0.4), ax + aw - SIZE * 0.4)
                self.draw("walk", flip=gap < 0)
            yield

    def do_treat(self, kind):
        text = "Got a treat for me? Or just pat me. Click me!"
        done = quick = 0                     # when the last pat ended, and how many came right after another
        while True:
            ev = yield from self.ask(kind, text, [("treat", "Give treat")], happy=text[0] != "G")
            if ev == "treat":
                self.earn(hearts=1)
                self.bubble.hide()
                yield from self.hop(2)
                text = random.choice(("Nom nom nom! 🍪", "Best treat ever!", "You're my favourite human."))
            elif ev == "pet":
                quick = quick + 1 if time.monotonic() - done < 0.7 else 0
                if self.pet == "turtle" and quick > 1 and not self.smart:
                    text, quick, self.startled = "Whoa, not so fast! Slow pats, please.", 0, time.monotonic()
                    continue
                self.earn(hearts=1)
                self.sound()
                yield from self.hearts()
                done = time.monotonic()
                text = random.choice(("Mmm, right there.", "Don't stop!", "I love pats."))
            elif ev != "bubble":
                return ev

    SIDES = {"bottom": None, "left": GdkPixbuf.PixbufRotation.CLOCKWISE, "right": GdkPixbuf.PixbufRotation.COUNTERCLOCKWISE,
             "top": GdkPixbuf.PixbufRotation.UPSIDEDOWN}
    HIDING = ((0.9, 0.5), (0.75, 0.42), (0.6, 0.36))      # each catch makes it harder: seconds in sight, and how much shows
    PEEKS = 12

    def peek(self, side, at, depth, pose="sit"):
        """Show the pet leaning in from one side of the screen, its head pointing inwards."""
        ax, ay, aw, _ = self.area
        pic = self.picture(pose)
        w, h = pic.get_width(), min(pic.get_height(), max(S, round(depth)))
        pic = pic.new_subpixbuf(0, 0, w, h)
        if self.SIDES[side] is not None:
            pic = pic.rotate_simple(self.SIDES[side])
        self.body.paint(pic, *{"bottom": (at - w / 2, self.floor - h), "top": (at - w / 2, ay),
                               "left": (ax, at - w / 2), "right": (ax + aw - h, at - w / 2)}[side])

    def do_hide(self, kind):
        goal = len(self.HIDING)
        ev = yield from self.read(kind, f"I'll peek in from any side of the screen, and I get faster every time. Catch me {goal} times!",
                                  [("go", "Go hide")], head="Hide and seek?")
        if ev != "go":
            return ev
        self.bubble.hide()
        yield from self.walk(self.edge(), 420)
        self.body.clear()
        ax, ay, aw, ah = self.area
        start, caught, side = time.monotonic(), 0, None
        for _ in range(self.PEEKS):
            wait = time.monotonic() + random.uniform(0.3, 1.1)
            while time.monotonic() < wait:
                yield
            side = random.choice([i for i in self.SIDES if i != side])
            low, room = (ax, aw) if side in ("top", "bottom") else (ay, ah)
            at = low + random.uniform(SIZE / 2, room - SIZE / 2)
            stay, shows = self.HIDING[caught]
            self.event, came = None, time.monotonic()
            while (t := time.monotonic() - came) < stay and self.event != "pet":
                self.peek(side, at, SIZE * shows * min(1, t / 0.1, (stay - t) / 0.1))
                yield
            if self.event == "pet":
                self.event, caught, came = None, caught + 1, time.monotonic()
                while time.monotonic() - came < 0.5:         # a happy face, so you know you got it
                    self.peek(side, at, SIZE * 0.62, "happy")
                    yield
            self.body.clear()
            if caught == goal:
                break
        took = time.monotonic() - start
        if caught:
            self.earn(hearts=caught)
        self.x = ax + aw * random.uniform(0.3, 0.7)
        yield from self.hop(2)
        head = "You caught me!" if caught == goal else "So close!" if caught == goal - 1 else "I win!"
        text = (f"All {goal} times, in {took:.0f} seconds. Sharp eyes!" if caught == goal
                else f"You caught me {some(caught, 'time')} out of {goal}." if caught else "I'm a very good hider.")
        return (yield from self.read(kind, text, head=head, happy=True))


    # ---- the pets' own games -----------------------------------------------
    lent = False             # is the monkey's toy under a cup?

    def game(self, kind, intro, play):
        """Explain a game, play it as often as they like, and hand out hearts.

        play is a script that returns (hearts, headline, text), or how the visit goes on if it was cut short.
        """
        ev = yield from self.read(kind, intro, [("go", "Let's play")], head=C.KINDS[kind] + "?")
        while ev in ("go", "again"):
            try:
                out = yield from play(kind)
            finally:
                self.stage.clear()
                self.hoop.clear()
                self.lent = False
            if isinstance(out, str):
                return out
            hearts, head, text = out
            self.bubble.hide()
            if hearts:
                self.earn(hearts=hearts)
                yield from self.hop(2)
            ev = yield from self.read(kind, text, [("again", "Play again")], head=head, happy=bool(hearts))
        return ev

    def quits(self):
        """Did they ask to stop? Returns how the visit goes on, or None. Other clicks stay where they are."""
        if self.event in (BYE, NEXT, "pet"):
            ev, self.event = self.event, None
            return NEXT if ev == "pet" else ev
        return None

    def spend(self, seconds, happy=False):
        """Let some time pass. Returns early, with how the visit goes on, if they want to stop."""
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if ev := self.quits():
                return ev
            self.idle(happy)
            yield
        return None

    def tile_click(self, seconds=45):
        """Wait for a click on one of the bubble's tiles, and return its number, or how the visit goes on."""
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if ev := self.quits():
                return ev
            ev, self.event = self.event, None
            if isinstance(ev, tuple) and ev[0] == "tile":
                return ev[1]
            self.idle()
            yield
        return "timeout"

    # The monkey's cups
    SHUFFLES = ((4, 0.55), (6, 0.42), (8, 0.31))       # for each round: how many swaps, and seconds for one

    def do_cups(self, kind):
        return (yield from self.game(kind, "I'll hide my toy under a cup and shuffle. Three rounds, faster each time!", self.play_cups))

    def play_cups(self, kind):
        w, h = round(SIZE * 1.625), round(SIZE * 1.25)
        left, won = self.x + SIZE * 0.62, 0
        slots = [0, 1, 2]                    # which place each cup is at

        def show(places=None, lifts=(0, 0, 0), toy=False):
            places = places or [(P.CUPS[s], 0) for s in slots]
            pic = P.cups(w, h, places, lifts, P.CUPS[slots[self.toy]] if toy else None)
            self.stage.paint(to_pixbuf(pic), left, self.floor - h * 192 / 200)

        def lift(cups, down=False, seconds=0.35):
            began = time.monotonic()
            while (t := (time.monotonic() - began) / seconds) < 1:
                k = math.sin(t * math.pi / 2)
                show(lifts=[(1 - k if down else k) if i in cups else 0 for i in range(3)], toy=True)
                self.idle()
                yield
        for n, (swaps, seconds) in enumerate(self.SHUFFLES):
            self.toy = random.randrange(3)
            self.lent = True
            self.say(kind, "Keep an eye on my toy!", setup=f"Round {n + 1} of {len(self.SHUFFLES)}")
            yield from lift([self.toy])
            if ev := (yield from self.spend(0.9)):
                return ev
            yield from lift([self.toy], down=True)
            for _ in range(swaps):
                a, b = random.sample(range(3), 2)
                began = time.monotonic()
                while (t := (time.monotonic() - began) / seconds) < 1:
                    if ev := self.quits():
                        return ev
                    k, side = (1 - math.cos(t * math.pi)) / 2, math.sin(t * math.pi)
                    places = [(P.CUPS[s], 0) for s in slots]
                    places[a] = P.CUPS[slots[a]] + (P.CUPS[slots[b]] - P.CUPS[slots[a]]) * k, side
                    places[b] = P.CUPS[slots[b]] + (P.CUPS[slots[a]] - P.CUPS[slots[b]]) * k, -side
                    show(places)
                    self.idle()
                    yield
                slots[a], slots[b] = slots[b], slots[a]
            show()
            self.say(kind, "Which cup is it under?", setup=f"Round {n + 1} of {len(self.SHUFFLES)}")
            pick, end = None, time.monotonic() + 45
            while pick is None:
                if ev := self.quits():
                    return ev
                if time.monotonic() > end:
                    return "timeout"
                ev, self.event = self.event, None
                if isinstance(ev, tuple) and ev[0] == "at":
                    x = (ev[1] - left) / h * 200
                    pick = next((i for i in range(3) if abs(P.CUPS[slots[i]] - x) < 38), None)
                self.idle()
                yield
            right = pick == self.toy
            won += right
            yield from lift({pick} if right else {pick, self.toy})
            self.say(kind, "There it is!" if right else "It was over here!", head="Yes!" if right else "Oh no!")
            if ev := (yield from self.spend(1.4, happy=right)):
                return ev
            yield from lift({pick} if right else {pick, self.toy}, down=True)
        if won == 3:
            return won, "You can't be fooled!", "All three! How do you do that?"
        if won:
            return won, "Good eyes!", f"You found my toy {some(won, 'time')} out of 3."
        return won, "Got you!", "Even I nearly lost track of it."

    # The frog's flies
    FLIES = 12

    def do_flies(self, kind):
        return (yield from self.game(kind, f"{self.FLIES} flies are coming. Click them, and I'll do the rest!", self.play_flies))

    def play_flies(self, kind):
        self.bubble.hide()
        ax, ay, aw, _ = self.area
        w, h = round(SIZE * 5.4), round(SIZE * 3.2)
        left, top = min(max(self.x - w / 2, ax), ax + aw - w), self.floor - h
        mouth = self.x - left, h - SIZE * 0.5
        self.swarm, sent, caught, tongue, due = [], 0, 0, None, time.monotonic() + 0.4
        while sent < self.FLIES or self.swarm or tongue:
            if ev := self.quits():
                return ev
            now = time.monotonic()
            if sent < self.FLIES and now > due and len(self.swarm) < 3:
                side = random.choice((-1, 1))
                self.swarm.append(dict(born=now, side=side, y=random.uniform(0.12, 0.6) * h, swing=random.uniform(2.2, 4), phase=random.random() * 6,
                                       stay=random.uniform(3.2, 4) - sent * 0.09))
                sent, due = sent + 1, now + random.uniform(0.7, 1.2)
            for f in self.swarm:             # across, up and down, and back a little now and then
                t = (now - f["born"]) / f["stay"]
                along = t + math.sin(t * 9 + f["phase"]) * 0.05
                f["x"] = w * (along if f["side"] > 0 else 1 - along)
                f["at"] = f["y"] + math.sin(t * f["stay"] * f["swing"] + f["phase"]) * h * 0.09
            self.swarm = [f for f in self.swarm if now - f["born"] < f["stay"]]
            ev, self.event = self.event, None
            if isinstance(ev, tuple) and ev[0] == "at" and not tongue:
                x, y = ev[1] - left, ev[2] - top
                near = min(self.swarm, key=lambda f: math.hypot(f["x"] - x, f["at"] - y), default=None)
                if near and math.hypot(near["x"] - x, near["at"] - y) < 34 * S:
                    self.swarm.remove(near)
                    tongue, caught = (now, near["x"], near["at"]), caught + 1
            line, spots = None, [(f["x"], f["at"]) for f in self.swarm]
            if tongue:
                t = (now - tongue[0]) / 0.3
                if t >= 1:
                    tongue = None
                else:
                    k = math.sin(t * math.pi)
                    tip = mouth[0] + (tongue[1] - mouth[0]) * k, mouth[1] + (tongue[2] - mouth[1]) * k
                    line = (*mouth, *tip)
                    spots.append((tongue[1], tongue[2]) if t < 0.5 else tip)
            self.stage.paint(to_pixbuf(P.flies(w, h, S, spots, line, now % 60)), left, top)
            self.idle(bool(line))
            yield
        return min(5, (caught + 1) // 2), ("What a feast!" if caught >= self.FLIES * 0.8 else "Yum!" if caught else "I'm still hungry!"), \
            f"{caught} of {self.FLIES} flies." + (" I'm so full." if caught >= self.FLIES * 0.8 else "")

    # The hamster's pairs
    SEEDS = ("🌻", "🥜", "🌰", "🌽", "🎃", "🍉")

    def do_pairs(self, kind):
        return (yield from self.game(kind, "I hid my snacks in pairs. Can you find them all?", self.play_pairs))

    def play_pairs(self, kind):
        self.deck = random.sample(self.SEEDS * 2, 12)
        self.say(kind, None, tiles=[("",)] * 12)
        tries, done, first = 0, set(), None
        while len(done) < 12:
            i = yield from self.tile_click()
            if isinstance(i, str):
                return i
            if i in done or i == first:
                continue
            self.bubble.tile(i, self.deck[i], open=True)
            if first is None:
                first = i
                continue
            tries += 1
            if self.deck[i] == self.deck[first]:
                done |= {i, first}
                for n in (i, first):
                    self.bubble.tile(n, done=True)
            else:
                if ev := (yield from self.spend(0.9)):
                    return ev
                for n in (i, first):
                    self.bubble.tile(n, "", open=False)
            first = None
        if ev := (yield from self.spend(0.6, happy=True)):
            return ev
        return 3 if tries <= 10 else 2 if tries <= 14 else 1, "All found!", f"It took you {tries} tries." + (" What a memory!" if tries <= 10 else "")

    # The red panda's pattern
    COLOURS = (("●", "red"), ("▲", "blue"), ("■", "green"), ("★", "gold"))
    LONGEST = 7

    def do_copy(self, kind):
        return (yield from self.game(kind, "Watch the colours, then repeat them. One more each time!", self.play_copy))

    def play_copy(self, kind):
        self.pattern = [random.randrange(4)]
        self.say(kind, None, head="Watch...", tiles=[(sign, "big", colour) for sign, colour in self.COLOURS], across=2)
        while True:
            self.pattern.append(random.randrange(4))
            self.bubble.head.set_text("Watch...")
            self.watching = True
            if ev := (yield from self.spend(0.7)):
                return ev
            for i in self.pattern:
                self.bubble.tile(i, lit=True)
                if ev := (yield from self.spend(0.45)):
                    return ev
                self.bubble.tile(i, lit=False)
                if ev := (yield from self.spend(0.16)):
                    return ev
            self.event, self.watching = None, False
            self.bubble.head.set_text("Your turn!")
            for right in self.pattern:
                i = yield from self.tile_click(20)
                if isinstance(i, str):
                    return i
                self.bubble.tile(i, lit=True)
                if i != right:
                    self.startled = time.monotonic()
                    self.bubble.head.set_text("Oops!")
                    if ev := (yield from self.spend(1.2)):
                        return ev
                    got = len(self.pattern) - 1
                    return max(0, got - 1), "So close!" if got > 3 else "Oops!", f"You remembered {got} in a row." if got > 1 else "Shall we try again?"
                if ev := (yield from self.spend(0.2)):
                    return ev
                self.bubble.tile(i, lit=False)
            if len(self.pattern) == self.LONGEST:
                return 5, "Perfect!", f"All {self.LONGEST} in a row. You beat me!"

    # The owl's quiz
    QUESTIONS, THINK = 5, 10                 # how many, and seconds for each

    def do_quick(self, kind):
        return (yield from self.game(kind, f"{self.QUESTIONS} questions, true or false, {self.THINK} seconds each. Ready?", self.play_quick))

    def play_quick(self, kind):
        won = 0
        for n in range(self.QUESTIONS):
            q, true, *why = self.bag.pick("truth", self.feeds.more("truth"), C.TRUTH)
            self.answer = "yes" if true else "no"
            count = f"Question {n + 1} of {self.QUESTIONS} · {won} right"
            self.say(kind, q, setup=count, bar=True, picks=[("yes", "True"), ("no", "False")])
            began, ev = time.monotonic(), None
            while (t := (time.monotonic() - began) / self.THINK) < 1 and ev not in ("yes", "no"):
                if stop := self.quits():
                    return stop
                ev, self.event = self.event, None
                self.bubble.progress(1 - t)
                self.idle()
                yield
            right = ev == self.answer
            won += right
            marks = [(None, f"✓  {name}" if key == self.answer else name, "right" if key == self.answer else "wrong" if key == ev else "plain")
                     for key, name in (("yes", "True"), ("no", "False"))]
            self.say(kind, why[0] if why and why[0] else q, setup=count, picks=marks,
                     head="Right!" if right else "Too slow!" if ev not in ("yes", "no") else "Not quite!")
            if stop := (yield from self.spend(2.4, happy=right)):
                return stop
        self.progress.solved += won
        return won, "Perfect score!" if won == self.QUESTIONS else "Well done!" if won > 2 else "Tricky ones!", f"{won} of {self.QUESTIONS} right."


    # ---- games with more to move -------------------------------------------
    mouse = None             # where the mouse last was over the stage

    def pressed(self):
        """Was there a click, on the stage or on the bubble's button?"""
        ev, self.event = self.event, None
        return ev == "push" or isinstance(ev, tuple) and ev[0] == "at"

    def lane(self, wide, high):
        """A strip of the floor around the pet that notices the mouse, as (left, width, height)."""
        ax, _, aw, _ = self.area
        w, h = min(aw, round(SIZE * wide)), round(SIZE * high)
        self.mouse = None
        return min(max(self.x - w / 2, ax), ax + aw - w), w, h

    def clear_floor(self, wide):
        """Go to the left end of a stretch in the middle of the screen."""
        self.bubble.hide()
        yield from self.walk(self.area[0] + self.area[2] / 2 - SIZE * wide / 2, 420)

    # The cat's yarn
    POUNCES = 8

    def do_yarn(self, kind):
        return (yield from self.game(kind, f"Move the yarn with your mouse. I'll pounce {self.POUNCES} times. Don't let me get it!", self.play_yarn))

    def play_yarn(self, kind):
        self.bubble.hide()
        left, w, h = self.lane(7, 1.7)
        low, high = left + BALL, left + w - BALL
        self.yarn, spin = min(max(self.x + SIZE * 1.2, low), high), 0.0
        empty = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, True, 8, w, h)
        empty.fill(0)

        def roll():
            nonlocal spin
            if self.mouse is not None:
                step = min(max(self.mouse - self.yarn, -950 * S / FPS), 950 * S / FPS)
                self.yarn = min(max(self.yarn + step, low), high)
                spin += step / (BALL / 2)
            n = int(spin / math.tau * 24) % 24
            if ("wool", n) not in self.frames:
                self.frames["wool", n] = to_pixbuf(P.wool(BALL, n * math.tau / 24))
            self.extra.paint(self.frames["wool", n], self.yarn - BALL / 2, self.floor - BALL)
            self.stage.paint(empty, left, self.floor - h)      # on top, so it feels the mouse everywhere
        missed = 0
        for n in range(self.POUNCES):
            calm = time.monotonic() + max(0.35, 1.1 - n * 0.09) + random.uniform(0, 0.5)
            while time.monotonic() < calm:       # creep closer
                if ev := self.quits():
                    return ev
                gap = self.yarn - self.x
                if abs(gap) > SIZE * 1.1:
                    self.x += math.copysign(210 * S / FPS, gap)
                    self.draw("walk", flip=gap < 0)
                else:
                    self.idle()
                roll()
                yield
            began, home = time.monotonic(), self.x
            while (t := time.monotonic() - began) < 0.4:         # a wiggle gives it away
                self.x = home + math.sin(t * 45) * 3 * S
                self.draw("happy")
                roll()
                yield
            reach = SIZE * 2.6
            spot = home + min(max(self.yarn - home, -reach), reach)
            began = time.monotonic()
            while (t := (time.monotonic() - began) / 0.36) < 1:
                self.x = home + (spot - home) * t
                self.draw("walk", flip=spot < home, up=math.sin(t * math.pi) * 60 * S)
                roll()
                yield
            self.x = spot
            if abs(self.yarn - self.x) < SIZE * 0.34:
                yield from self.hop(1)
                self.yarn = min(max(self.x + random.choice((-1, 1)) * SIZE * 1.3, low), high)
            else:
                missed += 1
        self.extra.clear()
        head = "Too quick for me!" if missed >= self.POUNCES * 0.75 else "Good moves!" if missed >= self.POUNCES / 2 else "My yarn!"
        return min(5, (missed + 1) // 2), head, f"You got away {some(missed, 'time')} out of {self.POUNCES}."

    # The bunny's carrots
    CARROTS = 15

    def do_carrots(self, kind):
        return (yield from self.game(kind, "It's raining carrots! Move me with your mouse to catch them.", self.play_carrots))

    def play_carrots(self, kind):
        self.bubble.hide()
        left, w, h = self.lane(5.4, 3.4)
        self.falling, sent, caught, due = [], 0, 0, time.monotonic() + 0.6
        while sent < self.CARROTS or self.falling:
            if ev := self.quits():
                return ev
            self.event, now = None, time.monotonic()
            if sent < self.CARROTS and now > due:
                near = self.falling[-1]["x"] if self.falling else w / 2           # never out of reach from the last one
                x = min(max(near + random.uniform(-1.9, 1.9) * SIZE, SIZE * 0.4), w - SIZE * 0.4)
                self.falling.append(dict(x=x, y=-20 * S, speed=(215 + sent * 9) * S, turn=random.uniform(-0.5, 0.5)))
                sent, due = sent + 1, now + 1.05 - sent * 0.025
            step = 0 if self.mouse is None else min(max(self.mouse - self.x, -720 * S / FPS), 720 * S / FPS)
            self.x = min(max(self.x + step, left + SIZE * 0.4), left + w - SIZE * 0.4)
            if abs(step) > 4 * S:
                self.draw("walk", flip=step < 0)
            else:
                self.idle()
            for f in list(self.falling):
                f["y"] += f["speed"] / FPS
                f["turn"] += 0.03
                if h - SIZE * 0.95 < f["y"] < h - SIZE * 0.25 and abs(left + f["x"] - self.x) < SIZE * 0.42:
                    self.falling.remove(f)
                    caught += 1
                elif f["y"] > h - 14 * S:
                    self.falling.remove(f)
            self.stage.paint(to_pixbuf(P.carrots(w, h, S, [(f["x"], f["y"], f["turn"]) for f in self.falling])), left, self.floor - h)
            yield
        head = "Carrot champion!" if caught >= self.CARROTS * 0.8 else "Crunchy!" if caught else "Oh no, my carrots!"
        return min(5, (caught + 2) // 3), head, f"{caught} of {self.CARROTS} carrots."

    # The penguin's ice
    SLIDES = (1.7, 1.35, 1.05)               # seconds for the arrow to cross the ice, for each go

    def do_ice(self, kind):
        return (yield from self.game(kind, "I'll slide to wherever the arrow is when you push. Aim for the target!", self.play_ice))

    def play_ice(self, kind):
        yield from self.clear_floor(4.6)
        home, w, h = self.x, round(SIZE * 5.4), round(SIZE * 1.2)
        left, points = home - SIZE * 0.55, 0
        near, far = home + SIZE, home + SIZE * 4.4

        def show(arrow=None):
            self.stage.paint(to_pixbuf(P.ice(w, h, S, arrow=None if arrow is None else arrow - left)), left, self.floor - h)

        def freeze():
            """The ice goes behind the penguin, and the see-through stage in front, so it gets the clicks."""
            self.hoop.paint(to_pixbuf(P.ice(w, h, S, self.target - left)), left, self.floor - h)
            show()
            for layer in (self.body, self.stage):
                layer.get_window().raise_()
        for n, cross in enumerate(self.SLIDES):
            self.target = near + (far - near) * random.uniform(0.3, 0.95)
            freeze()
            self.say(kind, "Push me when the arrow is on the target!", buttons=[("push", "Push!")], setup=f"Slide {n + 1} of {len(self.SLIDES)} · {some(points, 'point')}")
            began = time.monotonic()
            while True:
                if ev := self.quits():
                    return ev
                self.arrow = near + (far - near) * (1 - math.cos((time.monotonic() - began) / cross * math.pi)) / 2
                if self.pressed():
                    break
                if time.monotonic() - began > 60:
                    return "timeout"
                show(self.arrow)
                self.idle()
                yield
            self.bubble.hide()
            spot, began = self.arrow, time.monotonic()
            while (t := (time.monotonic() - began) / 1.3) < 1:
                self.x = spot + (home - spot) * (1 - t) ** 2.2
                self.draw("slide")
                show()
                yield
            self.x = spot
            off = abs(spot - self.target)
            got = 2 if off < 13 * S else 1 if off < 38 * S else 0
            points += got
            if got:
                yield from self.hop(got)
            self.say(kind, None, head=("Missed it!", "On the target!", "Bullseye!")[got], more=False)
            if ev := (yield from self.spend(1.1, happy=bool(got))):
                return ev
            self.bubble.hide()
            if n + 1 < len(self.SLIDES):
                yield from self.walk(home, 420)
        best = 2 * len(self.SLIDES)
        head = "Ice cold!" if points >= best - 1 else "Nice slides!" if points > 1 else "Slippery, isn't it?"
        return min(5, points), head, f"{points} of {best} points."

    # The panda's tower
    TALL = 9

    def do_bamboo(self, kind):
        return (yield from self.game(kind, "Drop each piece on the one below. What sticks out falls off!", self.play_bamboo))

    def play_bamboo(self, kind):
        w, h = round(SIZE * 2.3), round(SIZE * 2.4)
        left, wide = self.x + SIZE * 0.85, w / S
        self.pieces = [(wide / 2, 92)]
        self.say(kind, "Click to drop it!", buttons=[("push", "Drop it!")])

        def show(loose=None):
            self.stage.paint(to_pixbuf(P.tower(w, h, S, self.pieces, loose)), left, self.floor - h + 2 * S)
        while len(self.pieces) <= self.TALL:
            size, began = self.pieces[-1][1], time.monotonic()
            pace, rest = 2 + len(self.pieces) * 0.17, h / S - 4 - (len(self.pieces) + 1) * P.STALK
            start = random.choice((-1, 1))
            while True:
                if ev := self.quits():
                    return ev
                self.loose = wide / 2 + start * math.cos((time.monotonic() - began) * pace) * 72
                if self.pressed():
                    break
                if time.monotonic() - began > 45:
                    return "timeout"
                show((self.loose, size, rest - 34))
                self.idle()
                yield
            x, under = self.loose, self.pieces[-1][0]
            for i in range(5):
                show((x, size, rest - 34 + 34 * (i + 1) / 5))
                self.idle()
                yield
            off = x - under
            if abs(off) < 5:                     # as good as perfect
                self.pieces.append((under, size))
            elif size - abs(off) > 6:
                self.pieces.append((under + off / 2, size - abs(off)))
            else:
                for i in range(12):
                    show((x, size, rest + i * i * 2.4))
                    self.idle()
                    yield
                break
            show()
        built = len(self.pieces) - 1
        show()
        if ev := (yield from self.spend(0.8, happy=built > 3)):
            return ev
        head = "All the way up!" if built == self.TALL else "What a tower!" if built > 5 else "It was tasty anyway."
        return min(5, (built + 1) // 2), head, f"{some(built, 'piece')} high" + (", and I'm hungry now." if built > 5 else ".")

    # The turtle's race
    BEAT, STEPS = 0.75, 16                   # seconds between beats, and how many good steps it takes

    def do_race(self, kind):
        return (yield from self.game(kind, "I'm racing a snail! Click each time the ring closes on the dot. Slow and steady wins.", self.play_race))

    def play_race(self, kind):
        yield from self.clear_floor(4.8)
        home, w, h = self.x, round(SIZE * 5.8), round(SIZE * 1.9)
        left, finish = home - SIZE * 0.5, home + SIZE * 4.5
        length, began = finish - home, time.monotonic() + 1
        snail_time = self.STEPS * self.BEAT * 1.28
        gone, goal, last, good = 0.0, 0.0, 0.0, 0
        while True:
            if ev := self.quits():
                return ev
            now = time.monotonic()
            self.beat = (now - began) / self.BEAT % 1
            snail = max(0, now - began) / snail_time
            if self.pressed() and now > began - self.BEAT / 4:
                if now - last < self.BEAT * 0.45:
                    self.startled = now          # too fast: it ducks into its shell
                elif now - self.startled > STARTLED:
                    right = self.beat < 0.2 or self.beat > 0.78
                    good += right
                    goal = min(1, goal + (1 if right else 0.3) / self.STEPS)
                last = now
            hiding = now - self.startled < STARTLED
            if not hiding:
                gone = min(goal, gone + 1 / self.STEPS / (self.BEAT * 0.7) / FPS)
            self.x = home + gone * length
            if goal > gone and not hiding:
                self.draw("walk")
            else:
                self.idle()
            self.stage.paint(to_pixbuf(P.track(w, h, S, home + min(1, snail) * length - left, finish - left, self.beat)), left, self.floor - h)
            if gone >= 1 or snail >= 1:
                break
            yield
        if gone >= 1:
            return 4, "Slow and steady!", f"We beat the snail, with {some(good, 'perfect step')}."
        return 1, "Beaten by a snail!", f"We got {gone:.0%} of the way. Wait for the ring to close."


def main():
    ap = argparse.ArgumentParser(description="A cartoon pet that visits with news, facts and tiny breaks.")
    ap.add_argument("--kind", choices=C.KINDS, help="start this activity, also if the app is already running")
    ap.add_argument("--pet", choices=P.PETS, help="start with this pet")
    ap.add_argument("--open", choices=("play", "saved", "topics", "friends", "settings", "quit"),
                    help="open a window (or quit) in the running app")
    opts = ap.parse_args()
    GLib.set_prgname("desktop-buddy")        # lets the desktop match windows to the menu icon
    app = Buddy(opts)
    if opts.open or opts.kind:
        app.register(None)
        if app.get_is_remote():              # already running, so just pass the request on
            if opts.kind:
                app.activate_action("start", GLib.Variant("s", opts.kind))
            if opts.open:
                app.activate_action(opts.open, None)
            Gio.bus_get_sync(Gio.BusType.SESSION, None).flush_sync(None)
            return
        if opts.open == "quit":
            return
        if opts.open:
            GLib.idle_add(lambda: app.activate_action(opts.open, None) and False)
    app.run([])
    os._exit(0)              # don't wait for downloads; files are always saved whole


if __name__ == "__main__":
    main()
