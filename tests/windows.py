"""Play now, saving, topics, friends, sound and settings."""
from harness import B, app, check, press, run, saved, until

a = app(pet=None)
played = []
B.sounds.play = lambda pet, folder: played.append(pet)


def script():
    yield 0.6
    a.show_library("play")
    yield 0.4
    check("Play now lists every activity", all(find(a.library, n) for n in B.C.KINDS.values()))
    press(a.library, "Did you know")
    check("a pet brings the chosen activity", (yield from until(lambda: a.bubble.get_visible() and a.bubble.kind == "dyk", 14)))
    check("the window gets out of the way", not a.library.get_visible() and not a.badge.get_visible())
    press(a.bubble, "☆")
    check("the star saves it", [i["kind"] for i in saved("SAVED")] == ["dyk"])
    a.play("word")
    yield from until(lambda: a.bubble.kind == "word" and a.bubble.get_visible(), 5)
    check("can switch while a pet is out", a.bubble.kind == "word")
    a.show_library("saved")
    yield 0.3
    press(a.library, "Remove")
    check("Remove forgets it", saved("SAVED") == [])
    a.show_library("topics")
    a.library.entry.set_text("  react   js ")
    a.library.entry.activate()
    a.library.add_topic("REACT JS")
    check("topics are tidied, saved and not doubled", saved("SETTINGS")["topics"] == ["react js"])
    a.cfg["learn"] = [{"name": n, "words": [n], "tags": []} for n in ("Chess", "Baking")]
    a.feeds.learning = B.C.Learning(a.cfg["learn"])
    a.feeds.news = [(n, "https://example.com", n) for n in ("AI · X", "LLMs · X", "Chess · Medium", "Baking · X", "Chess · X")]
    order = [i[0] for items in a.reading_order() for i in items]
    check("learning topics come first, general AI last", {*order[:3]} == {"Chess · X", "Chess · Medium", "Baking · X"}
          and order[3:] == ["LLMs · X", "AI · X"] and order.index("Chess · X") < order.index("Chess · Medium"))
    a.show_library("topics")
    a.stop_learning("Chess")
    check("a learning topic can be removed", [t["name"] for t in saved("SETTINGS")["learn"]] == ["Baking"] and len(a.feeds.news) == 3)
    a.earn(hearts=5)
    check("five hearts unlock the bow", "bow" in a.flash)
    a.show_library("friends")
    press(a.library, "Bow")
    check("outfits can be chosen", a.outfit() == "bow")
    a.earn(breaks=1)
    check("breaks start a streak", a.progress.streak() == 1)
    seen = set()
    for page in ("settings", "play", "saved", "topics", "friends"):
        a.show_library(page)
        yield 0.3
        seen.add((*a.library.get_position(), *a.library.get_size()))
    check("every page has the same size and place", len(seen) == 1)
    a.show_panel()
    a.sound_switch.clicked()
    check("sounds switch on", a.cfg["sound"] and played)
    press(a.library, "Riddles")
    check("a chip switches something off", saved("SETTINGS")["off"] == ["riddle"])
    press(a.library, "Riddles")
    check("and on again", saved("SETTINGS")["off"] == [])
    a.brief_switch.clicked()
    check("the brief has its own switch", saved("SETTINGS")["off"] == ["brief"])
    for name in B.C.KINDS.values():
        press(a.library, name)
    check("one thing always stays on", len(set(B.C.KINDS) - set(a.cfg["off"])) == 1)
    a.cfg["off"].clear()
    press(a.library, "30")
    check("the time between visits can be changed", saved("SETTINGS")["minutes"] == 30)
    b = app()
    check("a fresh start remembers it all", b.cfg == a.cfg and b.progress.hearts == 5)


def find(w, name):
    if isinstance(w, B.Gtk.Button) and getattr(w.get_child(), "get_text", str)() == name:
        return True
    return isinstance(w, B.Gtk.Container) and any(find(c, name) for c in w.get_children())


run(a, script())
