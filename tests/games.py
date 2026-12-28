"""Catch and basketball. Usage: games.py catch|hoops"""
import random
import sys

from harness import B, app, check, drop_ball, grab_ball, run, until

game = sys.argv[1]
a = app(game)


def catch():
    grab_ball(a)
    yield 0.05
    drop_ball(a)
    a.ball.update(vx=-600 * B.S, vy=-1200 * B.S)
    yield 0.4
    grab_ball(a)
    yield 1
    check("holding the ball makes the pet wait", not a.bubble.get_visible())
    drop_ball(a)
    check("the pet brings it back", (yield from until(a.bubble.get_visible, 20)))
    check("a catch earns hearts", a.progress.hearts >= 1)
    a.play("hoops")                         # switching in the middle of a game
    yield from until(lambda: a.rim and a.bubble.get_visible(), 15)
    check("switching games works", a.rim is not None and a.hoop.get_visible())


def hoops():
    def odds(change, tries=300):
        good = 0
        for _ in range(tries):
            b = dict(a.ball, y=a.floor - B.SIZE * 0.85)
            b["vx"], b["vy"] = a.aim(b, random.uniform(105, 150))
            change(b)
            good += next(e for e in iter(lambda: a.fly(b), 0) if e) == "score"
        return good / tries
    check("a perfect shot always scores", odds(lambda b: None) > 0.98)
    check("a sloppy throw scores sometimes", 0.2 < odds(lambda b: (b.update(vx=b["vx"] * random.uniform(.75, 1.25)), a.help_aim(b))) < 0.95)
    for _ in range(3):
        vx, vy = a.aim(a.ball)
        before = a.bubble.shown
        grab_ball(a)
        yield 0.05
        drop_ball(a)
        a.ball.update(vx=vx, vy=vy)
        yield from until(lambda: a.bubble.shown > before, 28)
        if "win" in a.bubble.head.get_text():
            break
    check("three baskets end the match", "win" in a.bubble.head.get_text())
    a.send(B.BYE)
    yield from until(lambda: a.script is None, 12)
    check("everything is tidied away", a.rim is None and a.ball is None and not a.hoop.get_visible())


def script():
    yield from until(lambda: a.ball and a.bubble.get_visible(), 18)
    yield from (catch if game == "catch" else hoops)()


run(a, script())
