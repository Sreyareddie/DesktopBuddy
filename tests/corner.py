"""The face in the corner: opening, closing, Do Not Disturb and screen changes."""
from harness import B, Gdk, app, check, run, until

a = app(pet=None)
a.do_not = None
quiet = [False]
a.quiet = lambda: quiet[0]
restarts = []
a.restart = lambda: restarts.append(1)


def click(fx, fy):
    e = Gdk.Event.new(Gdk.EventType.BUTTON_PRESS)
    e.button.button, e.button.window, e.button.send_event = 1, a.badge.get_window(), True
    e.button.x, e.button.y = fx * a.badge.SIZE, fy * a.badge.SIZE
    e.set_device(Gdk.Display.get_default().get_default_seat().get_pointer())
    a.badge.event(e)


def script():
    yield 1.2
    check("starts as a face, not a walking pet", a.badge.get_visible() and not a.body.get_visible())
    a.badge.set_hover(True)
    click(.80, .21)
    yield 0.3
    check("x closes it and books the next visit", not a.badge.get_visible() and not a.body.get_visible() and a.timer)
    quiet[0] = True
    a.remind()
    check("stays hidden during Do Not Disturb", not a.badge.get_visible())
    quiet[0] = False
    a.remind()
    yield 0.7
    quiet[0] = True
    a.on_quiet_change()
    check("hides when Do Not Disturb starts", not a.badge.get_visible())
    quiet[0] = False
    a.on_screens_changed()
    yield from until(lambda: not a.checking, 8)
    check("ignores a screen change that changes nothing", not restarts)
    a.screens = []
    a.on_screens_changed()
    yield from until(lambda: not a.checking, 8)
    check("restarts for a new screen layout", len(restarts) == 1)
    a.remind()
    yield 0.7
    pet = a.badge.pet
    a.badge.set_hover(False)
    click(.45, .6)
    yield 1.5
    check("clicking the face brings that pet", a.body.get_visible() and a.pet == pet)
    yield from until(a.bubble.get_visible, 14)
    a.send(B.BYE)
    check("it leaves when told", (yield from until(lambda: a.script is None, 14)))


run(a, script())
