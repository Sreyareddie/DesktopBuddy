"""Special days, lessons, the week in AI, naps, streak parties and pets that come together."""
import ctypes
import json
from datetime import datetime

from harness import B, app, check, opened, run, saved, until

with open(B.QUESTIONS, "w") as f:
    json.dump({"Baking": [{"q": f"Question {n}?", "right": "Yes", "wrong": ["No", "Maybe"], "why": "Because."} for n in range(3)],
               "junk": [{"q": "no answers"}, 5]}, f)
a = app(pet=None)
del a.news_tag
clock = [datetime(2026, 12, 31, 9)]          # a Thursday
a.now = lambda: clock[0]
a.cfg.update(alerts=False, off=["brief"], learn=[{"name": n, "words": [n], "tags": []} for n in ("Baking", "Chess")])
a.feeds.learning = B.C.Learning(a.cfg["learn"])
a.feeds.news = [(f"{n} article {i}", f"https://example.com/{n}{i}", f"{n} · Example") for n in ("Baking", "Chess") for i in range(3)]


def shows(kind, more=lambda: True):
    return until(lambda: a.bubble.get_visible() and a.bubble.kind == kind and a.bubble.age >= 7 and more(), 16)


def leave():
    a.send(B.BYE)
    yield from until(lambda: a.script is None, 16)


def script():
    yield 0.8
    # ---- lessons
    check("unusable questions are dropped", list(a.lessons.questions) == ["Baking"])
    check("a lesson is due", a.new_kind() == "learn")
    a.play("learn")
    yield from shows("learn")
    check("the first lesson is an article on the first topic", a.bubble.text.get_text().startswith("Baking article"))
    a.send("open")
    yield from until(lambda: a.script is None, 16)
    check("opening it counts as a lesson", len(opened) == 1 and a.lessons.note("Baking") == "1 lesson")
    check("one lesson a day", not a.lesson_due())
    clock[0] = datetime(2027, 1, 8, 9)
    check("the next day has a question", a.lessons.question_due("2027-01-08") == "Baking" and a.lesson_due())
    a.play("learn")
    yield from shows("learn")
    check("the question comes first", a.bubble.text.get_text().startswith("Question"))
    n = a.bubble.shown
    a.send(next(f"opt{i}" for i in range(3) if option(i) == "Yes"))
    yield from shows("learn", lambda: a.bubble.shown > n)
    check("a right answer counts", saved("LESSONS")["topics"]["Baking"] == {"read": 1, "asked": 1, "right": 1})
    n = a.bubble.shown
    a.send("lesson")
    yield from shows("learn", lambda: a.bubble.shown > n)
    check("then a lesson on another topic", a.bubble.text.get_text().startswith("Chess article"))
    yield from leave()
    check("closing it isn't a lesson, but it's done for today", a.lessons.note("Chess") == "Not started" and not a.lesson_due())
    a.play("learn")
    yield from shows("learn")
    check("Play now gives an extra question", a.bubble.text.get_text().startswith("Question"))
    yield from leave()
    again = B.lessons.Lessons(B.LESSONS, B.QUESTIONS)
    check("lessons survive a restart", again.topics == a.lessons.topics and again.shown == "2027-01-08")

    # ---- the week in AI, on that Friday
    a.feeds.week = [B.C.Story(f"Story {i}", f"https://example.com/w{i}", f"Site {i // 2}", B.time.time() - 86400 * (i % 6), sites=1 + i % 3)
                    for i in range(20)]
    check("no weekly list in the morning", not a.week_due())
    clock[0] = datetime(2027, 1, 8, 15)
    a.bag.note("days", "newyear 2027")
    a.badge.vanish()
    a.look_out()
    check("on Friday afternoon the face says so", a.badge.tag == "week")
    a.start_visit()
    yield from shows("week")
    (x, y), (w, h) = a.bubble.get_position(), a.bubble.get_size()
    check("ten stories that fit the screen", len(B.C.top_of_week(a.feeds.week)) == 10 and y > a.area[1] and x >= a.area[0] and w <= a.area[2]
          and y + h <= a.floor)
    yield from leave()
    check("once a week", not a.week_due())
    old = B.C.Story("Old", "https://example.com/old", "X", B.time.time() - 8 * 86400)
    week = B.C.remember([old, a.feeds.week[0]], [a.feeds.week[0]._replace(sites=5), a.feeds.week[1]])
    check("stories are joined, and old ones go", [s.title for s in week] == ["Story 0", "Story 1"] and week[0].sites == 5)

    # ---- special days
    a.bag.used.pop("days")
    clock[0] = datetime(2027, 1, 1, 0, 1)
    a.badge.vanish()
    a.look_out()
    check("a New Year face in the corner", a.badge.tag == "newyear")
    a.dismiss()
    check("closing it is enough", a.special() is None)
    a.library.set_birthday("not a date")
    check("a wrong date is ignored", a.cfg["birthday"] is None)
    a.library.set_birthday("March 14")
    a.library.hide()
    check("the birthday is saved", saved("SETTINGS")["birthday"] == [3, 14] and B.birthday("29 Feb") == [2, 29])
    check("and remembered", app().cfg["birthday"] == [3, 14])
    clock[0] = datetime(2027, 3, 14, 10)
    a.look_out()
    check("the face says happy birthday", a.badge.tag == "birthday")
    a.start_visit()
    yield from until(lambda: a.second.get_visible(), 10)
    check("two pets come together", a.pal and a.pal != a.pet and a.second.get_visible())
    yield from shows("day")
    check("in party hats, with confetti", a.outfit() == "party" and a.sky.get_visible())
    check("confetti lets clicks through", input_rectangles(a.sky) == 0 and input_rectangles(a.body) > 0)
    pal = a.pal
    a.play("catch")
    yield from shows("catch")
    check("a game sends the second pet home", pal and a.pal is None and not a.second.get_visible())
    yield from leave()
    check("and the party ends", a.party is None and not a.sky.get_visible() and not a.special())

    # ---- streaks and habits
    days = [B.date.today() - B.timedelta(days=d) for d in range(1, 5)]
    a.progress.breaks = {d.isoformat(): 1 for d in days}
    a.earn(breaks=1)
    check("a five-day streak is a party", a.party and "5 days" in a.flash)
    a.party = a.flash = None
    a.earn(breaks=1)
    check("only once that day", a.party is None)
    a.opts.kind, a.pet = "dyk", None
    a.script = a.visit("dog")
    B.GLib.timeout_add(1000 // B.FPS, a.tick)
    yield 1
    check("the dog runs in after a ball", a.extra.get_visible() and a.body.get_visible())
    yield from shows("dyk")
    a.pet = "cat"
    a.said -= B.NAP_AFTER
    yield 0.5
    check("the cat dozes off", any(k[:2] == ("cat", "nap") for k in a.frames))
    yield from leave()


def input_rectangles(w):
    """How many areas of a window can be clicked, according to the X server."""
    x, ext = ctypes.CDLL("libX11.so.6"), ctypes.CDLL("libXext.so.6")
    x.XOpenDisplay.restype = ctypes.c_void_p
    ext.XShapeGetRectangles.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int)]
    count, order = ctypes.c_int(-1), ctypes.c_int()
    ext.XShapeGetRectangles(x.XOpenDisplay(None), w.get_window().get_xid(), 2, ctypes.byref(count), ctypes.byref(order))
    return count.value


def option(i):
    """The words on the bubble's i-th answer."""
    picks = [w for w in walk(a.bubble) if isinstance(w, B.Gtk.Button) and w.get_style_context().has_class("pick")]
    return picks[i].get_child().get_text()


def walk(w):
    yield w
    for c in w.get_children() if isinstance(w, B.Gtk.Container) else ():
        yield from walk(c)


run(a, script())
