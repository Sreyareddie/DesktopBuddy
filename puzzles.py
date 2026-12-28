"""Puzzles the app makes up itself, so they never run out. Add your own words and groups."""
import random

# ---- word scramble: word, hint -------------------------------------------
WORDS = [
    ("penguin", "A bird in a dinner jacket"), ("rainbow", "Sun and rain make one"), ("biscuit", "Goes well with tea"),
    ("umbrella", "Handy on a wet day"), ("volcano", "A mountain with a temper"), ("library", "Quiet, and full of stories"),
    ("giraffe", "Has a very long view"), ("blanket", "Keeps you cosy"), ("pyramid", "Ancient, pointy and Egyptian"),
    ("dolphin", "A clever swimmer"), ("popcorn", "Cinema food"), ("compass", "Always knows where north is"),
    ("octopus", "Eight arms, three hearts"), ("holiday", "Time off"), ("balloon", "Floats at parties"),
    ("pancake", "Flat and flipped"), ("chimney", "Smoke goes up it"), ("dragon", "Breathes fire"),
    ("pirate", "Looks for treasure"), ("teapot", "Short and stout"), ("bicycle", "Two wheels, no engine"),
    ("cupcake", "A small treat with icing"), ("monsoon", "A season of heavy rain"), ("harbour", "Where boats rest"),
    ("jigsaw", "A picture in pieces"), ("tornado", "Spinning wind"), ("whisper", "A very quiet voice"),
    ("feather", "Birds are covered in them"), ("lantern", "A light you can carry"), ("mystery", "Something for a detective"),
    ("pumpkin", "Carved in October"), ("unicorn", "A horse with something extra"), ("avocado", "Green, and great on toast"),
    ("squirrel", "Hides nuts and forgets where"), ("backpack", "A bag with two straps"), ("snowman", "Doesn't like spring"),
    ("astronaut", "Works above the sky"), ("butterfly", "Used to be a caterpillar"), ("chocolate", "Dark, milk or white"),
    ("crocodile", "All teeth and patience"), ("dinosaur", "Long gone, except for birds"), ("firework", "Bright, loud and brief"),
    ("hedgehog", "A small, spiky garden visitor"), ("igloo", "A house made of snow"), ("keyboard", "You're probably near one"),
    ("magnet", "Pulls metal"), ("mushroom", "Grows in damp places"), ("necklace", "Worn below the chin"),
    ("orchestra", "Many instruments, one tune"), ("pillow", "Your head's best friend"), ("robot", "A machine that does jobs"),
    ("sandwich", "Something between two slices"), ("telescope", "For looking at stars"), ("violin", "Four strings and a bow"),
    ("waterfall", "A river taking a jump"), ("yoghurt", "Creamy, and often has fruit in it"), ("zebra", "Black, white and stripy"),
    ("cinnamon", "A spice for buns"), ("elephant", "Big ears and a trunk"), ("window", "You can see through it"),
]


def scramble(word):
    """The word's letters in a different order, spaced out."""
    letters = list(word.upper())
    while "".join(letters) in (word.upper(), word.upper()[::-1]):
        random.shuffle(letters)
    return " ".join(letters)


# ---- odd one out: the odd one, the others, why ---------------------------
TRICKY = [
    ("Dolphin", ("Shark", "Tuna", "Salmon"), "A dolphin is a mammal. The rest are fish."),
    ("Bat", ("Robin", "Owl", "Eagle"), "A bat is a mammal. The rest are birds."),
    ("Spider", ("Ant", "Bee", "Beetle"), "A spider has eight legs. The rest are insects, with six."),
    ("Penguin", ("Swan", "Falcon", "Swallow"), "Penguins can't fly."),
    ("Pluto", ("Mars", "Venus", "Neptune"), "Pluto is a dwarf planet."),
    ("Sydney", ("Canberra", "Ottawa", "Wellington"), "Sydney isn't a capital city. Australia's is Canberra."),
    ("9", ("7", "11", "13"), "9 is 3 × 3. The rest are prime numbers."),
    ("Frog", ("Snake", "Lizard", "Turtle"), "A frog is an amphibian. The rest are reptiles."),
    ("Violin", ("Flute", "Trumpet", "Clarinet"), "You blow into the others."),
    ("Strawberry", ("Grape", "Banana", "Blueberry"), "To a botanist, the others are true berries and a strawberry isn't."),
    ("Diamond", ("Gold", "Silver", "Copper"), "Diamond is carbon. The rest are metals."),
    ("HTML", ("Python", "Java", "Ruby"), "HTML describes pages. The rest are programming languages."),
    ("Cube", ("Square", "Circle", "Triangle"), "A cube is solid. The rest are flat."),
    ("Brazil", ("Chile", "Peru", "Mexico"), "Brazil speaks mostly Portuguese. The rest speak mostly Spanish."),
    ("Kenya", ("India", "Japan", "Thailand"), "Kenya is in Africa. The rest are in Asia."),
    ("Nile", ("Everest", "K2", "Kilimanjaro"), "The Nile is a river. The rest are mountains."),
    ("Moon", ("Sun", "Sirius", "Polaris"), "The Moon isn't a star. It only reflects sunlight."),
    ("Ace", ("Rook", "Bishop", "Knight"), "An ace is a card. The rest are chess pieces."),
    ("Golf", ("Tennis", "Badminton", "Volleyball"), "Golf is played without a net."),
    ("Peanut", ("Almond", "Walnut", "Cashew"), "Peanuts grow underground and are related to beans."),
    ("Koala", ("Panda", "Polar bear", "Grizzly"), "A koala is a marsupial. The rest are bears."),
    ("Seahorse", ("Starfish", "Jellyfish", "Cuttlefish"), "Despite the names, only the seahorse is a fish."),
    ("Paper", ("Level", "Radar", "Kayak"), "The others read the same backwards."),
]
GROUPS = [   # what one is, what many are, members (nothing that would fit two groups)
    ("a fruit", "fruits", ("Apple", "Mango", "Pear", "Peach", "Cherry", "Plum")),
    ("an instrument", "instruments", ("Piano", "Flute", "Guitar", "Harp", "Trumpet", "Cello")),
    ("a country", "countries", ("Norway", "Peru", "Kenya", "Japan", "Canada", "Portugal")),
    ("a tool", "tools", ("Hammer", "Saw", "Chisel", "Spanner", "Screwdriver", "Pickaxe")),
    ("a dance", "dances", ("Waltz", "Tango", "Foxtrot", "Samba", "Rumba", "Polka")),
    ("a cheese", "cheeses", ("Brie", "Cheddar", "Gouda", "Feta", "Parmesan", "Halloumi")),
    ("a bird", "birds", ("Robin", "Owl", "Eagle", "Sparrow", "Parrot", "Heron")),
    ("a tree", "trees", ("Oak", "Willow", "Birch", "Maple", "Cedar", "Beech")),
    ("a dog breed", "dog breeds", ("Poodle", "Beagle", "Labrador", "Dachshund", "Corgi", "Husky")),
    ("a fabric", "fabrics", ("Cotton", "Silk", "Denim", "Velvet", "Linen", "Tweed")),
    ("a pasta shape", "pasta shapes", ("Penne", "Fusilli", "Spaghetti", "Linguine", "Farfalle", "Macaroni")),
    ("a currency", "currencies", ("Yen", "Euro", "Peso", "Rupee", "Dollar", "Krona")),
    ("a gemstone", "gemstones", ("Ruby", "Emerald", "Sapphire", "Opal", "Topaz", "Garnet")),
    ("a piece of furniture", "furniture", ("Sofa", "Wardrobe", "Bookcase", "Armchair", "Desk", "Stool")),
]


def mixed(odd, others, why):
    """One puzzle as (name to remember it by, options, index of the right one, why)."""
    options = [odd, *others]
    name = ", ".join(sorted(options))
    random.shuffle(options)
    return name, options, options.index(odd), why


def odd_ones():
    """The tricky, hand-written ones, and a few made up from the groups."""
    made = []
    for _ in range(10):
        (one, _, few), (_, many, lots) = random.sample(GROUPS, 2)
        odd = random.choice(few)
        made.append(mixed(odd, random.sample(lots, 3), f"{odd} is {one}. The rest are {many}."))
    return [mixed(*t) for t in TRICKY], made


# ---- what comes next -----------------------------------------------------
def pattern():
    """One number pattern as (first five numbers, options, index of the right one, why)."""
    r, n = random.randint, 6
    kind = random.choice(("add", "take", "double", "triple", "squares", "sum", "gaps", "plus", "zigzag", "halve"))
    if kind == "add":
        a, d = r(1, 20), r(3, 12)
        row, why = [a + d * i for i in range(n)], f"Add {d} each time."
    elif kind == "take":
        a, d = r(70, 99), r(3, 11)
        row, why = [a - d * i for i in range(n)], f"Take away {d} each time."
    elif kind == "double":
        a = r(1, 9)
        row, why = [a * 2 ** i for i in range(n)], "Double it each time."
    elif kind == "triple":
        a = r(1, 4)
        row, why = [a * 3 ** i for i in range(n)], "Multiply by 3 each time."
    elif kind == "squares":
        a = r(1, 7)
        row = [(a + i) ** 2 for i in range(n)]
        why = f"Square numbers: {a + n - 1} × {a + n - 1} = {row[-1]}."
    elif kind == "sum":
        row = [r(1, 5), r(2, 7)]
        while len(row) < n:
            row.append(row[-1] + row[-2])
        why = "Each number is the two before it, added together."
    elif kind == "gaps":
        a, d = r(1, 15), r(1, 4)
        row, why = [a + sum(range(d, d + i)) for i in range(n)], "The gap grows by one each time."
    elif kind == "plus":
        row = [r(1, 6)]
        while len(row) < n:
            row.append(row[-1] * 2 + 1)
        why = "Double it and add 1."
    elif kind == "zigzag":
        up, down = r(5, 9), r(1, 4)
        row = [r(1, 12)]
        while len(row) < n:
            row.append(row[-1] + (up if len(row) % 2 else -down))
        why = f"Add {up}, then take away {down}."
    else:
        a = r(1, 6)
        row, why = [a * 2 ** (n - 1 - i) for i in range(n)], "Halve it each time."
    *shown, answer = row
    near = {answer + d for d in (-10, -4, -3, -2, -1, 1, 2, 3, 4, 10)}
    options = sorted([answer] + random.sample(sorted(v for v in near if v > 0 and v not in shown), 2))
    return ", ".join(map(str, shown)), [str(o) for o in options], options.index(answer), why
