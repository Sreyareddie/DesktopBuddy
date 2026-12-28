"""Opens activities one after another and presses their first button. Usage: activities.py kind kind ..."""
import sys

from harness import B, app, check, run, until

FIRST = {"riddle": "show", "joke": "show", "emoji": "show", "trivia": "opt1", "scramble": "hint", "number": "opt1", "odd": "opt1", "truth": "opt1", "rather": "a", "breathe": "go", "eyes": "go",
         "stretch": "did", "water": "did", "catch": "throw", "hoops": "shoot", "treat": "pet", "hide": "go"}
WAIT = {"breathe": 40, "eyes": 28, "catch": 15, "hoops": 28, "hide": 20}
kinds = sys.argv[1:] or list(B.C.KINDS)
a = app(kinds[0])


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
                yield from until(lambda: a.body.get_visible() and a.body.shape and a.body.shape[1] < B.SIZE * 0.6, 12)
                a.send("pet")
            done = yield from until(lambda: a.bubble.shown > before + (kind in ("breathe", "eyes")) and a.bubble.get_visible(),
                                    WAIT.get(kind, 8))
            check(f"{kind}: carries on after the click", done)
        yield 0.2


run(a, script())
