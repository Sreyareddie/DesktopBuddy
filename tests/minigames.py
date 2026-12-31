"""Plays the pets' own games to the end. Usage: minigames.py cups flies pairs copy quick"""
import sys

from harness import B, app, check, run, until

a = app(pet=None)
hearts = lambda: a.progress.hearts


def begin(kind):
    a.play(kind)
    yield from until(lambda: a.bubble.get_visible() and a.bubble.kind == kind and a.bubble.age >= 7, 16)
    check(f"{kind}: its own pet brings it", a.pet == B.C.OWNER[kind] and a.bubble.kind == kind)
    a.send("go")
    yield 0.1


def over(seconds=8):
    """Wait for the result, which offers another go."""
    return until(lambda: a.bubble.get_visible() and "Play again" in words(a.bubble), seconds)


def words(w):
    from harness import words as inside
    return inside(w)


def cups():
    for n in range(3):
        yield from until(lambda: a.bubble.text.get_text().startswith("Which"), 12)
        if n == 0:
            check("cups: the toy is out of his arms", a.lent)
            yield 0.4
        (x, y), (w, h) = a.stage.spot, a.stage.shape
        before = a.bubble.shown
        # Where is it? The picture knows: ask the game itself through the cup it lifts.
        slot = place[0]
        wrong = n == 2
        a.on_stage(None, click(x + B.P.CUPS[(slot + wrong) % 3] / 200 * h, y + h / 2))
        yield from until(lambda: a.bubble.shown > before, 3)
        check(f"cups: round {n + 1}", a.bubble.head.get_text() == ("Oh no!" if wrong else "Yes!"))
    yield from over()
    check("cups: two of three", hearts() == 2 and "2 times" in a.bubble.text.get_text() and not a.lent and not a.stage.get_visible())


place = [None]
draw_cups = B.P.cups


def noted(w, h, places, lifts, toy_at=None):
    place[0] = min(range(3), key=lambda i: abs(B.P.CUPS[i] - places[a.toy][0]))
    return draw_cups(w, h, places, lifts, toy_at)


B.P.cups = noted


def click(x, y):
    return B.argparse.Namespace(button=1, type=B.Gdk.EventType.BUTTON_PRESS, x_root=x, y_root=y)


def flies():
    a.on_stage(None, click(a.area[0], a.area[1]))
    end = B.time.monotonic() + 40
    while "Play again" not in (words(a.bubble) if a.bubble.get_visible() else ()) and B.time.monotonic() < end:
        if a.swarm and "x" in a.swarm[0] and a.stage.spot:
            f, (x, y) = a.swarm[0], a.stage.spot
            if a.area[0] < x + f["x"] < a.area[0] + a.area[2]:
                a.on_stage(None, click(x + f["x"], y + f["at"]))
        yield 0.1
    check("flies: nearly all caught", a.bubble.head.get_text() == "What a feast!" and hearts() == 5)


def pairs():
    a.send(("tile", 0))
    yield 0.2
    check("pairs: a tile turns over", a.bubble.tiles[0].get_child().get_text() == a.deck[0])
    other = next(i for i in range(1, 12) if a.deck[i] != a.deck[0])
    a.send(("tile", other))
    yield 1.3
    check("pairs: and back if they differ", a.bubble.tiles[0].get_child().get_text() == "")
    for seed in a.SEEDS:
        for i in [i for i in range(12) if a.deck[i] == seed]:
            a.send(("tile", i))
            yield 0.15
    yield from over()
    check("pairs: found in seven tries", "7 tries" in a.bubble.text.get_text() and hearts() == 3)


def copy():
    a.LONGEST = 5
    for n in range(2, 6):
        yield from until(lambda: len(a.pattern) == n and not a.watching, 9)
        for i in list(a.pattern):
            a.send(("tile", i))
            yield 0.35
    yield from over()
    check("copy: a perfect game", a.bubble.head.get_text() == "Perfect!" and hearts() == 5)
    a.send("again")
    yield 0.3
    yield from until(lambda: not a.watching, 9)
    a.send(("tile", (a.pattern[0] + 1) % 4))
    yield from over()
    check("copy: a mistake ends it", hearts() == 5 and a.bubble.head.get_text() == "Oops!")


def quick():
    a.THINK, before = 2, hearts()
    for n in range(5):
        yield from until(lambda: a.bubble.bar and f"{n + 1} of 5" in " ".join(words(a.bubble)), 6)
        if n:                                # the first one runs out of time
            a.send(a.answer)
        yield 0.3
    yield from over()
    check("quick: four of five", a.bubble.text.get_text() == "4 of 5 right." and hearts() == before + 4 and a.progress.solved == 4)


def yarn():
    a.POUNCES = 4
    yield 0.4
    low, high = a.stage.spot[0], a.stage.spot[0] + a.stage.shape[0]
    end = B.time.monotonic() + 30
    while "Play again" not in (words(a.bubble) if a.bubble.get_visible() else ()) and B.time.monotonic() < end:
        a.mouse = high - 60 if a.x < (low + high) / 2 else low + 60      # always run to the far end
        yield 0.05
    check("yarn: keeping away works", int(a.bubble.text.get_text().split()[3]) >= 3 and hearts() >= 2)
    before = hearts()
    a.send("again")
    yield from until(lambda: not a.bubble.get_visible(), 3)
    yield from over(30)
    check("yarn: standing still doesn't", "0 times" in a.bubble.text.get_text() and hearts() == before)


def carrots():
    end = B.time.monotonic() + 40
    yield 0.3
    while "Play again" not in (words(a.bubble) if a.bubble.get_visible() else ()) and B.time.monotonic() < end:
        if a.falling:
            a.mouse = a.stage.spot[0] + max(a.falling, key=lambda f: f["y"])["x"]
        yield 0.04
    check("carrots: nearly all caught", a.bubble.head.get_text() == "Carrot champion!" and hearts() >= 4)


def ice():
    before = hearts()
    for n in range(3):
        yield from until(lambda: a.bubble.get_visible() and "Push!" in words(a.bubble), 12)
        end = B.time.monotonic() + 8
        while B.time.monotonic() < end and abs(a.arrow - a.target) > (12 if n else 99) * B.S:
            yield 0.005
        (a.on_stage(None, click(a.stage.spot[0] + 5, a.stage.spot[1] + 5)) if n else a.send("push"))
        yield from until(lambda: not a.bubble.get_visible(), 3)
    yield from over(12)
    check("ice: good aim scores", hearts() - before >= 3 and "of 6 points" in a.bubble.text.get_text())


def bamboo():
    before, a.TALL = hearts(), 5
    for n in range(1, 6):
        yield from until(lambda: len(a.pieces) == n, 5)
        yield 0.3
        end = B.time.monotonic() + 8
        while B.time.monotonic() < end and abs(a.loose - a.pieces[-1][0]) > 7:
            yield 0.005
        a.send("push")
    yield from over()
    check("bamboo: a full tower", a.bubble.head.get_text() == "All the way up!" and hearts() > before)
    a.send("again")
    yield 0.8
    while abs(a.loose - a.pieces[-1][0]) > 30:
        yield 0.01
    a.send("push")
    yield from until(lambda: len(a.pieces) == 2, 3)
    check("bamboo: what sticks out falls off", a.pieces[1][1] < a.pieces[0][1] - 4)
    a.send(B.BYE)
    yield from until(lambda: a.script is None, 16)


def race():
    a.STEPS = 8
    for pet in ("steady", "hasty"):
        yield from until(lambda: a.stage.get_visible(), 10)
        yield 0.8
        armed = True
        while not a.bubble.get_visible():
            if pet == "hasty":
                a.send("push")
                yield 0.12
                continue
            if armed and a.beat > 0.9:
                a.send("push")
                armed = False
            armed = armed or 0.3 < a.beat < 0.7
            yield 0.02
        yield from over()
        if pet == "steady":
            check("race: slow and steady wins", a.bubble.head.get_text() == "Slow and steady!" and hearts() == 4)
            a.send("again")
            yield from until(lambda: not a.bubble.get_visible(), 4)
        else:
            check("race: hurrying doesn't", a.bubble.head.get_text() == "Beaten by a snail!")


def script():
    yield 0.6
    for kind in sys.argv[1:] or B.C.OWNER:
        yield from begin(kind)
        yield from globals()[kind]()
    a.play(kind)
    yield from until(lambda: a.bubble.get_visible() and a.bubble.kind == kind and a.bubble.age >= 7, 16)
    a.send("go")
    yield from until(lambda: a.stage.get_visible() or a.bubble.kind != kind or kind in ("pairs", "copy", "quick"), 6)
    yield 0.6
    a.send(B.NEXT if a.bubble.get_visible() else "pet")
    yield from until(lambda: a.bubble.get_visible() and a.bubble.kind != kind, 8)
    check(f"{kind}: can be left halfway", a.bubble.kind != kind and not a.stage.get_visible() and not a.lent)
    a.send(B.BYE)
    yield from until(lambda: a.script is None, 16)


run(a, script())
