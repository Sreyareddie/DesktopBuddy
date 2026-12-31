"""Streaks over weekends, and friendships with each pet: hearts, levels, tricks, gifts and calling one over."""
from datetime import date

from harness import B, app, check, press, run, saved, until

a = app(pet=None)


class Today(date):
    now = date(2026, 12, 28)                 # a Monday

    @classmethod
    def today(cls):
        return cls.now


def streak(now, *days):
    Today.now, a.progress.breaks = date(2026, 12, now), {f"2026-12-{d}": 1 for d in days}
    return a.progress.streak()


def script():
    yield 0.6
    real, B.date = B.date, Today
    check("a weekend off doesn't end a streak", streak(28, 23, 24, 25, 28) == 4)
    check("also before Monday's first break", streak(28, 24, 25) == 2 and streak(27, 24, 25) == 2)
    check("a weekend break still counts", streak(28, 25, 26, 28) == 3)
    check("a weekday off does end it", streak(30, 28, 30) == 1 and streak(31, 28, 29) == 0 and streak(28) == 0)
    B.date, a.progress.breaks = real, {}

    a.pet = "panda"
    a.earn(hearts=3)
    a.earn(hearts=9)
    p = a.progress
    check("each pet has its own hearts, up to five a day", p.friends == {"panda": 5} and p.hearts == 12)
    check("a new friend is announced", a.flash.startswith("Bao is your friend now! New outfit unlocked: bow!") and p.friendship("panda") == "Friend · 5 of 15 ♥")
    p.friends["fox"], a.pet = 4, "fox"
    p.breaks = {(date.today() - B.timedelta(days=d)).isoformat(): 1 for d in (1, 2)}
    a.earn(breaks=1, hearts=1)
    check("a new friend doesn't hide a streak party", "Ember" in a.flash and "3 days" in a.flash and a.party)
    a.party, a.pet, p.breaks = None, "panda", {}
    del p.friends["fox"]
    check("strangers stay strangers", p.level("fox") == 0 and p.friendship("fox") == "0 of 5 ♥")
    p.grown = "2026-01-01", {"panda": 5}
    a.earn(hearts=1)
    check("the next day it grows again", p.friends["panda"] == 6)
    again = B.Progress(B.PROGRESS)
    check("friendships survive a restart", (again.friends, again.grown) == (p.friends, p.grown))
    with open(B.PROGRESS, "w") as f:
        f.write('{"hearts": 43, "solved": 2, "breaks": {"2026-12-31": 3}}')
    old = B.Progress(B.PROGRESS)
    check("an older file still works", old.hearts == 43 and old.breaks and old.friends == {})
    check("every pet has a trick and gifts", set(B.TRICKS) == set(B.C.GIFTS) == set(B.P.PETS))

    B.GIFT, p.friends = 1, {pet: 30 for pet in B.P.PETS}
    tricks = []
    for name in ("flip", "roll", "spin"):
        def noted(name=name, trick=getattr(a, "trick_" + name)):
            tricks.append(name)
            yield from trick()
        setattr(a, "trick_" + name, noted)
    a.show_library("friends")
    yield 0.4
    check("the page opens at the top", a.library.scroll.get_vadjustment().get_value() == 0)
    box, e = a.library.when, B.Gdk.Event.new(B.Gdk.EventType.BUTTON_PRESS)
    e.button.button, e.button.window, e.button.send_event = 1, box.get_window(), True
    e.set_device(B.Gdk.Display.get_default().get_default_seat().get_pointer())
    box.event(e)
    check("the birthday box takes the cursor when clicked", box.is_focus())
    find(a.library, "Bao").clicked()
    check("clicking a pet calls it over", a.pet == "panda" or a.script is not None)
    yield from until(lambda: a.bubble.get_visible() and a.bubble.kind == "gift", 16)
    check("a best friend does its trick and brings a gift", a.pet == "panda" and tricks == ["roll"] and a.bubble.kind == "gift")
    check("the gift is kept", saved("PROGRESS")["gifts"] == {"panda": 1} and p.next_gift("panda") is None)
    press(a.bubble, "Thank you!")
    yield from until(lambda: a.bubble.get_visible() and a.bubble.kind != "gift", 8)
    check("then the visit goes on", a.pet == "panda" and a.bubble.kind in B.C.KINDS)
    a.call("frog")
    yield from until(lambda: a.pet == "frog" and a.bubble.get_visible(), 8)
    check("another pet can be called during a visit", a.pet == "frog" and a.bubble.get_visible())
    a.send(B.BYE)
    yield from until(lambda: a.script is None, 16)
    for pet in ("frog", "owl"):
        a.pet, a.x = pet, a.area[0] + a.area[2] / 2
        for _ in a.greet():
            yield 0.03
    check("all three tricks work", tricks == ["roll", "flip", "spin"])
    a.body.clear()


def find(w, name):
    """The button with this pet's name on it."""
    if isinstance(w, B.Gtk.Button):
        return w if name in words(w) else None
    return next((f for c in w.get_children() if (f := find(c, name))), None) if isinstance(w, B.Gtk.Container) else None


def words(w):
    if isinstance(w, B.Gtk.Label):
        return [w.get_text()]
    return [t for c in w.get_children() for t in words(c)] if isinstance(w, B.Gtk.Container) else []


run(a, script())
