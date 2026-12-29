"""Opens activities one after another and presses their first button. Usage: activities.py kind kind ..."""
import sys

from harness import B, app, check, run, until

FIRST = {"riddle": "show", "joke": "show", "emoji": "show", "trivia": "opt1", "scramble": "hint", "number": "opt1", "odd": "opt1", "truth": "opt1", "rather": "a", "breathe": "go", "eyes": "go",
         "stretch": "did", "water": "did", "catch": "throw", "hoops": "shoot", "treat": "pet", "hide": "go"}
WAIT = {"breathe": 40, "eyes": 28, "catch": 15, "hoops": 28, "hide": 20}
kinds = sys.argv[1:] or list(B.C.KINDS)
a = app(kinds[0])
sides = []


def script():
    yield 1
    ax, ay, aw, _ = a.area
    for kind in kinds:
        a.cfg["topics"] = a.feeds.wanted = ["React"]
        a.feeds.refresh_topics()
        a.play(kind)
        seen = lambda: a.bubble.get_visible() and a.bubble.kind == kind and a.bubble.age >= 7
        shown = yield from until(seen, 16)
        x, y = a.bubble.get_position()
        w, h = a.bubble.get_size()
        check(f"{kind}: shows up and fits the screen",
              shown and x >= ax - 1 and x + w <= ax + aw + 1 and y >= ay)
        if kind in FIRST:
            before = a.bubble.shown
            a.send(FIRST[kind])
            if kind == "hide":
                ax, ay, aw, ah = a.area
                yield from until(lambda: a.bubble.shown == before and not a.bubble.get_visible() and not a.body.get_visible(), 8)
                end = B.time.monotonic() + 32
                while a.bubble.shown == before and B.time.monotonic() < end:
                    if a.body.get_visible() and a.body.shape and min(a.body.shape) < B.SIZE * 0.7:     # peeking, not hopping
                        (x, y), (w, h) = a.body.spot, a.body.shape
                        sides.append([n for n, ok in (("left", x == ax), ("right", x + w == ax + aw), ("top", y == ay),
                                                      ("bottom", y + h == a.floor)) if ok])
                        a.send("pet")
                    yield 0.1
                check("hide: always against a side of the screen", len(sides) >= 3 and all(sides))
                check("hide: three catches win", a.bubble.head.get_text() == "You caught me!")
            done = yield from until(lambda: a.bubble.shown > before + (kind in ("breathe", "eyes")) and a.bubble.get_visible(),
                                    WAIT.get(kind, 8))
            check(f"{kind}: carries on after the click", done)
        yield 0.2


run(a, script())
