"""Runs the real app in a throwaway folder, offline, with pretend clicks."""
import argparse
import json
import os
import shutil
import sys
import tempfile
import time
from types import SimpleNamespace

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import buddy as B  # noqa: E402
from gi.repository import Gdk, GLib  # noqa: E402

FOLDER = tempfile.mkdtemp(prefix="buddy-test-")
for _name in ("SETTINGS", "HISTORY", "SAVED", "PROGRESS", "FOUND", "SOUNDS", "LESSONS", "QUESTIONS"):
    setattr(B, _name, os.path.join(FOLDER, _name.lower()))
B.TOGETHER = 0                               # no second pet, except in the test about it
B.open_link = lambda url: opened.append(url)
opened, problems = [], []


class Feeds(B.C.Feeds):
    """Pretend online content, so tests don't need or bother the internet."""
    def __init__(self, path=None):
        super().__init__(path)
        story = [(f"Pretend story {i}", f"https://example.com/{i}") for i in range(5)]
        self.news = story
        self.ai = [B.C.Story(t, u, "Example", time.time() - 3600) for t, u in story]
        self.ai_at, self.week = time.time(), list(self.ai)
        self.today = [("1969: People landed on the Moon", "https://example.com/moon")]
        self.pool = {"dyk": ["Something surprising is true."], "science": story, "votes": [("Fly", "Swim", 60)]}

    def refresh(self):
        pass

    def refresh_topics(self):
        self.by_topic = {n: (time.time(), [(f"A story about {n}", "https://example.com/t", "Example")]) for n in self.wanted}


B.C.Feeds = Feeds


def app(kind=None, pet="fox"):
    a = B.Buddy(argparse.Namespace(kind=kind, pet=pet))
    a.set_application_id(f"local.desktopbuddy.test{os.getpid()}")
    a.quiet = lambda: False
    a.news_tag = lambda: None                # no brief or alert, except in the test about them
    return a


def check(what, ok):
    print(("  ok    " if ok else "  FAIL  ") + what, flush=True)
    if not ok:
        problems.append(what)


def until(test, seconds):
    end = time.time() + seconds
    while not test() and time.time() < end:
        yield 0.05
    return test()


def words(w):
    """Every text inside w."""
    if isinstance(w, B.Gtk.Label):
        return [w.get_text()]
    return [t for c in w.get_children() for t in words(c)] if isinstance(w, B.Gtk.Container) else []


def press(w, name):
    """Click the button with this text, somewhere inside w."""
    if isinstance(w, B.Gtk.Button) and name in words(w):
        w.clicked()
        return True
    return isinstance(w, B.Gtk.Container) and any(press(c, name) for c in w.get_children())


def grab_ball(a):
    b = a.ball
    a.on_ball_grab(None, SimpleNamespace(button=1, type=Gdk.EventType.BUTTON_PRESS, x_root=b["x"], y_root=b["y"] - 20))
    return b["x"], b["y"] - 20


def drop_ball(a):
    a.on_ball_drop(None, SimpleNamespace(button=1))


def saved(name):
    with open(getattr(B, name)) as f:
        return json.load(f)


def run(a, script):
    """Run a test script: a generator that yields how many seconds to wait."""
    hook = sys.excepthook

    def failed(kind, err, trace):
        problems.append(repr(err))
        hook(kind, err, trace)
    sys.excepthook = failed
    import traceback
    traceback.print_exc = lambda *_, **__: failed(*sys.exc_info())

    def step():
        try:
            GLib.timeout_add(int(next(script) * 1000), step)
        except StopIteration:
            a.quit()
        except Exception:
            failed(*sys.exc_info())
            a.quit()
        return False
    GLib.idle_add(step)
    a.run([])
    shutil.rmtree(FOLDER, ignore_errors=True)
    sys.stdout.flush()
    os._exit(1 if problems else 0)
