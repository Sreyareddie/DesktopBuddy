"""Things that need no screen: remembering, filtering and drawing."""
import os
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import content as C  # noqa: E402
import pets as P  # noqa: E402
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
check("trivia answers point at an option", all(0 <= i < len(o) for _, o, i in C.TRIVIA))
check("every pet has facts", all(C.ANIMAL[p] and p in C.SPECIES for p in P.PETS))
check("every activity has a group", set(C.COLOURS) == set(C.KINDS))
for pet in P.PETS:
    for pose in P.LOOP:
        for outfit in (None, *P.OUTFITS):
            P.render(pet, 40, pose, 0.1, outfit)
check("every pet draws in every pose and outfit", True)
check("movements loop without a jump", all(
    max(abs(a - b) for a, b in zip(P.render(pet, 60, pose, 0).tobytes(), P.render(pet, 60, pose, P.LOOP[pose]).tobytes())) < 12
    for pet in P.PETS for pose in P.LOOP))
sys.exit(bool(bad))
