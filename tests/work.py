"""Work mode: its hours, fewer visits, calmer content and leaving after two things."""
from datetime import datetime

from harness import B, app, check, press, run, saved, until

a = app(pet=None)
clock = [datetime(2026, 12, 29, 12, 0)]      # a Tuesday
a.now = lambda: clock[0]
a.cfg["work"] = {"on": True, "from": 11, "to": 20}


def at(day, hour, minute=0):
    clock[0] = datetime(2026, 12, day, hour, minute)
    return a.working()


def has(w, name):
    if isinstance(w, B.Gtk.Button) and getattr(w.get_child(), "get_text", str)() == name:
        return True
    return isinstance(w, B.Gtk.Container) and any(has(c, name) for c in w.get_children())


def script():
    yield 0.5
    check("covers exactly the chosen hours", [at(29, 10, 59), at(29, 11), at(29, 19, 59), at(29, 20)] == [False, True, True, False])
    check("Friday yes, Saturday and Sunday no", [at(25, 12), at(26, 12), at(27, 12)] == [True, False, False])
    at(29, 12)
    check("hourly at work", a.gap() == 60)
    at(29, 19, 50)
    check("back to normal soon after work", a.gap() == 30)
    at(29, 21)
    check("the usual gap in the evening", a.gap() == 20)
    kinds = {a.new_kind() for _ in range(300)}
    check("evenings have puzzles and games", kinds & {"riddle", "catch"})
    at(29, 12)
    kinds = {a.new_kind() for _ in range(300)}
    check("work has none, but does have breaks", kinds <= set(B.WORK_KINDS) and "eyes" in kinds and "dyk" in kinds)

    a.pet = "owl"
    check("a tie and glasses at work", a.look() == B.office.Look("neat", True, False))
    at(29, 19)
    check("a loose tie in the last hour", a.look().tie == "loose")
    at(25, 19)
    check("no tie on Friday", a.look().tie == "open")
    at(29, 12)
    a.cfg["outfit"], a.progress.hearts = "scarf", 99
    check("a scarf replaces the tie", a.look() == B.office.Look(None, True, False))
    a.cfg["outfit"] = "shades"
    check("sunglasses replace the glasses", a.look() == B.office.Look("neat", False, False))
    a.cfg["outfit"] = "season"

    a.play("catch")
    seen = lambda n: a.bubble.shown > n and a.bubble.get_visible() and a.bubble.age >= 7
    check("Play now still brings a game", (yield from until(lambda: seen(0) and a.bubble.kind == "catch", 16)))
    check("in work clothes, with the laptop put away", a.smart and a.lid is None)
    a.play("dyk")
    yield from until(lambda: seen(0) and a.bubble.kind == "dyk", 16)
    check("the first thing offers another", has(a.bubble, "Something else") and not has(a.bubble, "Back to work"))
    check("the laptop opens to read", (yield from until(lambda: a.lid == 1, 3)))
    a.dress("eyes")
    check("and shuts for a rest", (yield from until(lambda: a.lid == 0, 3)))
    places = []
    for up in (0, 3, 20, 40):
        a.draw("happy", up=up * B.S)
        places.append((a.body.spot[1] + a.body.shape[1], a.body.shape[1]))
    check("the desk stays put when the pet hops", len({bottom for bottom, _ in places}) == 1)
    check("and the window keeps its size during a hop", len({tall for _, tall in places[1:]}) == 1)
    n = a.bubble.shown
    press(a.bubble, "Something else")
    yield from until(lambda: seen(n), 10)
    check("the second is the last", has(a.bubble, "Back to work") and not has(a.bubble, "Something else"))
    press(a.bubble, "Back to work")
    check("then the pet leaves", (yield from until(lambda: a.script is None, 16)))
    left = a.due_at - B.time.monotonic()
    check("and comes back in an hour", 3590 < left <= 3600)

    a.show_panel()
    a.work_switch.clicked()
    check("switching it off is saved, and visits go back to normal",
          saved("SETTINGS")["work"]["on"] is False and a.due_at - B.time.monotonic() <= 1200)
    press(a.library, "+")
    check("the hours can be changed", saved("SETTINGS")["work"]["from"] == 12)


    a.cfg["work"]["on"] = True
    at(29, 21)
    a.dress("dyk")
    check("ordinary clothes after work", not a.smart)


run(a, script())
