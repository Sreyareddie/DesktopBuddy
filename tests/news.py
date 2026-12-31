"""The AI brief and big news alerts: when they show, what's in them, and when they don't."""
from datetime import datetime

from harness import B, app, check, opened, press, run, saved, until

a = app(pet=None)
del a.news_tag
clock, quiet = [datetime(2026, 12, 29, 10, 59)], [False]      # a Tuesday
a.now = lambda: clock[0]
a.quiet = lambda: quiet[0]
a.cfg["brief"], a.cfg["alerts"] = 11, True


def story(title, hours=2, major=False, by="Example"):
    return B.C.Story(title, f"https://example.com/{title[-1]}", by, B.time.time() - hours * 3600, major=major, titles=(title,))


def script():
    a.feeds.ai = [story(f"Plain story {i}", by=f"Site {i // 3}") for i in range(4)] + [story(f"Chatter {i}", by=B.C.HACKER_NEWS) for i in range(4)]
    a.feeds.releases = [story("Tool 1.2 is out")]
    yield 0.8
    check("no brief before its time", a.badge.get_visible() and a.badge.tag is None)
    clock[0] = datetime(2026, 12, 26, 12)
    check("none at the weekend", not a.brief_due())
    a.cfg["brief"], clock[0] = 0, datetime(2026, 12, 29, 4, 59)
    early = a.brief_due()
    clock[0] = datetime(2026, 12, 29, 7)
    check("at login means any time from 5", not early and a.brief_due())
    a.feeds.ai_at -= 3 * 3600
    check("but not with last night's news", not a.brief_due())
    a.feeds.ai_at, a.cfg["brief"], clock[0] = B.time.time(), 11, datetime(2026, 12, 29, 11)
    a.paused_until = B.time.monotonic() + 60
    a.look_out()
    check("nothing while paused", a.badge.tag is None)
    a.paused_until, quiet[0] = 0, True
    a.look_out()
    check("nothing during Do Not Disturb", a.badge.tag is None)
    quiet[0] = False
    a.look_out()
    yield 0.7
    check("at 11 the face says so", a.badge.tag == "brief" and a.badge.get_size()[0] > a.badge.SIZE * 2)
    check("and no pet walks in by itself", a.script is None)
    places = [s.by for s in a.brief()[0]]
    names = [s.title for s in a.brief()[0]]
    check("five stories, at most two from one place", len(names) == 5 and max(places.count(p) for p in places) == 2)
    a.start_visit()
    yield from until(lambda: a.bubble.get_visible() and a.bubble.kind == "brief", 14)
    check("clicking brings the brief", a.bubble.kind == "brief" and a.bubble.shown == 1)
    a.send(0)
    yield 0.4
    a.send(1)
    yield 0.4
    check("stories open, and the brief stays", len(opened) == 2 and a.bubble.get_visible() and a.bubble.shown == 1)
    a.send(B.BYE)
    yield from until(lambda: a.script is None, 14)
    check("once a day", not a.brief_due() and not any(s.title in names for s in a.fresh_ai()))

    a.look_out()
    check("ordinary news is no alert", not a.badge.get_visible())
    a.feeds.ai = [story("Old launch A", hours=60, major=True), story("Big launch B", major=True), story("Big launch C", major=True),
                  story("Big launch D", major=True)]
    a.look_out()
    yield 0.7
    check("big news shows in the corner", a.badge.tag == "alert" and a.big_news().title == "Big launch B")
    a.dismiss()
    a.look_out()
    check("closing it moves on", a.badge.tag == "alert" and a.big_news().title == "Big launch C")
    a.start_visit()
    yield from until(lambda: a.bubble.get_visible() and a.bubble.kind == "ai", 14)
    check("clicking brings the story", a.bubble.text.get_text() == "Big launch C")
    a.send(B.BYE)
    yield from until(lambda: a.script is None, 14)
    a.look_out()
    check("two alerts a day at most", a.big_news() is None and not a.badge.get_visible())
    clock[0] = datetime(2026, 12, 30, 9)
    check("and more the next day", a.big_news().title == "Big launch D")
    a.show_panel()
    a.alert_switch.clicked()
    check("alerts can be switched off", a.big_news() is None and saved("SETTINGS")["alerts"] is False)


run(a, script())
