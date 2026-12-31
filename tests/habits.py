"""Every pet's own way of coming in, and what it does while you read."""
from harness import B, app, check, run, until

a = app(pet=None)
poses, ups = [], []
draw = a.draw


def noted(pose="sit", flip=False, scale=1.0, up=0):
    poses.append((pose, round(a.x)))
    ups.append(up)
    draw(pose, flip, scale, up)


def visit(pet, kind="dyk"):
    poses.clear(), ups.clear()
    a.startled = 0
    a.opts.kind, a.event = kind, None
    a.script = a.visit(pet)
    B.GLib.timeout_add(1000 // B.FPS, a.tick)
    yield from until(lambda: a.bubble.get_visible() and a.bubble.age >= 7, 16)


def drew(pose):
    return any(p == pose for p, _ in poses)


def leave():
    a.send(B.BYE)
    yield from until(lambda: a.script is None, 16)


def script():
    a.draw = noted
    yield 0.6
    a.badge.vanish()
    corner = a.area[0] + a.area[2] + B.SIZE / 2
    yield from visit("penguin")
    check("the penguin slides in", poses[0][0] == "slide" and not drew("walk"))
    yield from leave()
    yield from visit("fox")
    first = next(i for i, (p, _) in enumerate(poses) if p == "walk")
    check("the fox looks around the corner first", first > 10 and min(x for _, x in poses[:first]) < corner - B.SIZE / 3)
    yield from leave()
    yield from visit("frog")
    check("the frog leaps in", max(ups) > 100 * B.S)
    a.said = B.time.monotonic()
    a.on_point()
    check("a frog isn't easily surprised", not a.startled)
    yield from leave()

    yield from visit("turtle")
    a.on_point()
    yield 0.3
    check("a turtle hides when a stranger points at it", drew("shell"))
    yield 1.8
    poses.clear()
    a.on_point()
    yield 0.3
    check("but only once per bubble", not drew("shell"))
    a.progress.friends["turtle"], a.startled = 5, 0
    a.on_point()
    check("and not from a friend", not a.startled)
    a.play("treat")
    yield from until(lambda: a.bubble.get_visible() and a.bubble.kind == "treat", 8)
    before = a.progress.hearts
    for _ in range(3):
        n = a.bubble.shown
        a.send("pet")
        yield from until(lambda: a.bubble.shown > n, 4)
    check("three quick pats are too fast for it", "Slow pats" in a.bubble.text.get_text() and a.progress.hearts == before + 2)
    yield 0.2
    check("so it hides", poses[-1][0] == "shell")
    yield 2
    n = a.bubble.shown
    a.send("pet")
    yield from until(lambda: a.bubble.shown > n, 4)
    check("slow ones are fine", a.progress.hearts == before + 3)
    yield from leave()

    yield from visit("redpanda")
    a.on_point()
    yield 0.3
    check("the red panda throws its paws up", drew("surprise"))
    a.pet, B.P.LOOP["habit"] = "panda", 0.3            # no need to wait for the third breath
    yield 2.6
    check("the panda has a snack", drew("habit"))
    poses.clear()
    a.smart = True
    yield 1
    check("but not at work", poses and not drew("habit"))
    yield from leave()


run(a, script())
