"""Things that need no screen: remembering, filtering and drawing."""
import os
import sys
import tempfile
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import content as C  # noqa: E402
import office  # noqa: E402
import pets as P  # noqa: E402
import puzzles  # noqa: E402
import sounds  # noqa: E402

bad = []


def check(what, ok):
    print(("  ok    " if ok else "  FAIL  ") + what)
    if not ok:
        bad.append(what)


with tempfile.TemporaryDirectory() as folder:
    path = os.path.join(folder, "history")
    seen = [C.Bag(path).pick("joke", C.JOKES)[0] for _ in C.JOKES]       # a new Bag is like a restart
    check("nothing repeats, even across restarts", len(set(seen)) == len(C.JOKES))
    bag = C.Bag()
    check("online items come first", {bag.pick("q", ["a", "b"], ["c"]) for _ in range(2)} == {"a", "b"})
    check("then the backup", bag.pick("q", ["a", "b"], ["c"]) == "c")
    for pet in P.PETS:
        sounds.make(pet, os.path.join(folder, pet + ".wav"))
    check("every pet has a sound", len([f for f in os.listdir(folder) if f.endswith(".wav")]) == len(P.PETS))
check("the filter drops grim and rude text", not C.nice("Ten people were killed") and not C.nice("some porn") and C.nice("A happy cat"))
for title, topic in (("Document Compressor in RAG", "RAG & search"), ("How to Build an Agent as a Distributed System", "AI agents"),
                     ("Exploring the Claude Code Harness", "Coding with AI"), ("Understanding Positional Embeddings in Modern LLMs", "LLMs"),
                     ("Why Database Connection Pools Become the Hidden Bottleneck", None), ("Black Coffee and a List of Three", None),
                     ("10 AI Tools to Make Money While You Sleep", None)):
    check(f"article topic: {title}", C.ai_topic(title) == topic)
now = time.time()
news = C.merge([C.Story(t, f"https://example.com/{i}", by, now - h * 3600, points=p) for i, (t, by, h, p) in enumerate((
    ("Anthropic releases Opus 9.9, its strongest yet", "The Verge", 2, 0), ("Introducing Claude Opus 9.9", "Anthropic", 5, 0),
    ("Senate passes data centre bill", "Wired", 1, 0), ("Why I stopped using Claude", C.HACKER_NEWS, 3, 2500),
    ("Bank uses Claude to improve service", "Anthropic", 1, 0), ("Old chips found in a museum", "Wired", 60, 0)))])
check("reports of the same story become one, led by the lab", news[0].title == "Introducing Claude Opus 9.9" and news[0].sites == 2)
check("the week leaves out opinions and tips", [s.title for s in C.top_of_week([C.Story(t, t, t, now) for t in (
    "Lab opens its model", "AI is fine | A Writer", "How to use AI", "6 ways to use AI", "‘I like AI’: a singer speaks")])] == ["Lab opens its model"])
check("only the launch is big news", [s.major for s in news] == [True] + [False] * 4)
check("older news comes last", news[-1].title.startswith("Old chips"))
check("unusable tools are dropped", C.tidy_tools([{"repo": "a/b"}, {"repo": "../../x/y"}, {"repo": "a"}, 3]) == [{"name": "b", "repo": "a/b"}])
learn = C.Learning(C.Learning.tidy([
    {"name": "Baking", "words": ["sourdough", "oven + bread"], "tags": ["baking", "../bad"]}, {"name": "Chess"}, {"words": ["x"]}, "junk"]))
check("unusable learning topics are dropped", learn.names == ["Baking", "Chess"] and learn.tags == ["baking"])
for title, topic in (("Why Sourdoughs Rise Slowly", "Baking"), ("Bread Without an Oven", "Baking"), ("Choosing an Oven", None),
                     ("Chess openings explained", "Chess"), ("Introducing our Sourdough Kit", None)):
    check(f"learning topic: {title}", learn.topic(title) == topic)
check("no settings, no learning topics", C.Learning.tidy(None) == [])
check("trivia answers point at an option", all(0 <= i < len(o) for _, o, i in C.TRIVIA))
many = [puzzles.pattern() for _ in range(5000)]
check("number patterns have three different answers", all(len(set(o)) == 3 and 0 <= i < 3 for _, o, i, _ in many))
check("number patterns don't clash", all(len({p[1][p[2]] for p in many if p[0] == row}) == 1 for row in {p[0] for p in many}))
odd = [p for _ in range(300) for part in puzzles.odd_ones() for p in part]
check("odd one out has four different options", all(len(set(o)) == 4 and 0 <= i < 4 for _, o, i, _ in odd))
members = [m for _, _, group in puzzles.GROUPS for m in group]
check("nothing fits two groups", len(set(members)) == len(members))
check("scrambled words are really scrambled", all(
    sorted(s) == sorted(w.upper()) and s != w.upper() for w, _ in puzzles.WORDS for s in [puzzles.scramble(w).replace(" ", "")]))
check("no puzzle is listed twice", all(len({C.key(i) for i in items}) == len(items)
                                       for items in (C.RIDDLES, C.EMOJI, C.TRUTH, C.TRIVIA, puzzles.WORDS)))
check("every pet has facts", all(C.ANIMAL[p] and p in C.SPECIES for p in P.PETS))
check("every activity has a group", set(C.COLOURS) == set(C.KINDS))
for pet in P.PETS:
    for pose in P.LOOP:
        for outfit in (None, *P.OUTFITS):
            P.render(pet, 40, pose, 0.1, outfit)
        for tie in ("neat", "loose", "open", None):
            P.render(pet, 40, pose, 0.1, None, office.Look(tie, True, True))
    for lid in (0, 0.2, 0.6, 1):
        office.desk(pet, 40, lid, None if lid == 0.2 else (0, 1))
check("every pet draws in every pose, outfit and work look", True)
check("movements loop without a jump", all(
    max(abs(a - b) for a, b in zip(P.render(pet, 60, pose, 0).tobytes(), P.render(pet, 60, pose, P.LOOP[pose]).tobytes())) < 12
    for pet in P.PETS for pose in P.LOOP))
ink = [sum(P.confetti(170, 100, t).getchannel("A").histogram()[1:]) for t in (0, P.POP, 1, 2, P.CONFETTI)]
check("the party popper starts and ends with nothing, and bursts in between", ink[0] == ink[4] == 0 < min(ink[1:4]))
smart = office.Look("neat", True, True)
check("the walk to work loops too", all(
    max(abs(a - b) for a, b in zip(P.render(pet, 60, "walk", 0, None, smart).tobytes(),
                                   P.render(pet, 60, "walk", P.LOOP["walk"], None, smart).tobytes())) < 12 for pet in P.PETS))
sys.exit(bool(bad))
