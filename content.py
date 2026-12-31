"""Everything the pets say. Add your own lines to any list."""
import html
import io
import ast
import csv
import json
import math
import os
import random
import re
import threading
import time
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
from typing import NamedTuple
from urllib.parse import quote, unquote

# key -> label shown in settings
KINDS = {
    "ai": "AI news", "brief": "AI brief", "week": "Week in AI", "learn": "Daily lesson", "topics": "My topics", "news": "AI articles", "animal": "Animal facts", "science": "Space & science",
    "today": "On this day", "dyk": "Did you know", "word": "Word of the day", "riddle": "Riddles",
    "trivia": "Trivia", "joke": "Jokes", "rather": "Would you rather",
    "emoji": "Guess the emoji", "scramble": "Word scramble", "number": "What comes next?",
    "odd": "Odd one out", "truth": "True or false", "breathe": "Breathing", "eyes": "Eye break",
    "stretch": "Tiny stretch", "water": "Water nudge", "catch": "Catch", "hoops": "Basketball",
    "treat": "Treats & pats", "hide": "Hide and seek", "cups": "Three cups", "flies": "Fly snack",
    "pairs": "Seed memory", "copy": "Copy me", "quick": "Quick quiz", "yarn": "Yarn chase", "carrots": "Carrot catch",
    "ice": "Ice slide", "bamboo": "Bamboo stack", "race": "Slow race",
}

# Settings sections, with the accent colour each one uses in its bubbles
GROUPS = {
    "Read": ("#3F73C4", ("ai", "brief", "week", "learn", "topics", "news", "today", "dyk", "animal", "science", "word")),
    "Puzzles & laughs": ("#A04FB5", ("riddle", "trivia", "joke", "rather", "emoji", "scramble", "number", "odd", "truth")),
    "Rest": ("#2C8763", ("breathe", "eyes", "stretch", "water")),
    "Play": ("#C2571A", ("catch", "hoops", "treat", "hide", "cups", "flies", "pairs", "copy", "quick",
                         "yarn", "carrots", "ice", "bamboo", "race")),
}
# Games that belong to one pet, who always brings them
OWNER = {"catch": "dog", "hide": "fox", "cups": "monkey", "flies": "frog", "pairs": "hamster", "copy": "redpanda", "quick": "owl",
         "yarn": "cat", "carrots": "bunny", "ice": "penguin", "bamboo": "panda", "race": "turtle"}
TIMED = ("brief", "week", "learn")      # these have a time of their own, so they never come up by chance
COLOURS = {kind: colour for colour, kinds in GROUPS.values() for kind in kinds}

ANIMAL = {
    "dog": [
        "A dog's nose print is unique, a bit like a human fingerprint.",
        "Dogs have sweat glands in their paw pads, but they cool down mostly by panting.",
        "Greyhounds can reach around 70 km/h in a sprint.",
        "Puppies are born deaf and with their eyes closed. Both open after about two weeks.",
        "Basenjis rarely bark. They make a yodelling sound instead.",
        "Dogs have three eyelids. The third one helps protect the eye and keep it moist.",
    ],
    "cat": [
        "A group of cats can be called a clowder.",
        "Cats can't taste sweetness. They lack a working version of the gene for it.",
        "Cats can rotate their ears about 180 degrees.",
        "Adult cats mostly meow at people, and rarely at each other.",
        "Cats spend roughly 12 to 16 hours a day asleep. I call that commitment.",
        "Most orange cats are male, because the orange gene sits on the X chromosome.",
    ],
    "bunny": [
        "When a rabbit is really happy, it leaps and twists in the air. It's called a binky.",
        "Rabbits' teeth never stop growing.",
        "Rabbits can see almost all the way around, but have a small blind spot right in front of the nose.",
        "Rabbits thump their back feet to warn others of danger.",
        "Baby rabbits are called kits.",
        "Rabbits aren't rodents. They belong to a group called lagomorphs, along with hares and pikas.",
    ],
    "fox": [
        "Foxes belong to the dog family, but many have vertical pupils like a cat's.",
        "A group of foxes can be called a skulk.",
        "The fennec fox's giant ears help it lose heat in the desert.",
        "Red foxes can hear small animals moving underneath snow.",
        "A fox's tail is called a brush. It helps with balance and doubles as a blanket.",
        "Arctic foxes change colour, from white in winter to brown or grey in summer.",
    ],
    "penguin": [
        "A group of penguins on land is called a waddle.",
        "Gentoo penguins are the fastest swimming penguins, at up to about 35 km/h.",
        "Some penguins offer pebbles to a partner to help build the nest.",
        "Emperor penguin fathers balance the egg on their feet for about two months.",
        "Almost all wild penguins live in the Southern Hemisphere.",
        "Penguins have a gland that filters extra salt out of their blood, so they can drink seawater.",
    ],
    "frog": [
        "Frogs absorb water through their skin instead of drinking it.",
        "A group of frogs is called an army.",
        "Frogs use their eyes to help push food down when they swallow.",
        "Wood frogs can survive being partly frozen in winter, then thaw out in spring.",
        "Glass frogs have see-through skin on their bellies.",
        "The goliath frog is the largest in the world and can weigh over 3 kg.",
    ],
}

ANIMAL.update({
    "panda": [
        "Giant pandas can spend 10 to 16 hours a day eating, mostly bamboo.",
        "Pandas have an extra 'thumb', which is really a wrist bone that helps them hold bamboo.",
        "A newborn panda is about the size of a stick of butter.",
        "Pandas don't hibernate. They move to warmer spots lower down the mountain instead.",
        "Pandas are good climbers and can swim too.",
        "Giant pandas are bears, even though they eat almost only plants.",
    ],
    "redpanda": [
        "Red pandas aren't closely related to giant pandas. They have a family all of their own.",
        "Red pandas were named 'panda' decades before giant pandas were.",
        "A red panda wraps its fluffy tail around itself to keep warm.",
        "When startled, a red panda may stand on its back legs to look bigger.",
        "Red pandas can climb down a tree head first.",
        "Red pandas even have fur on the soles of their feet, for warmth and grip.",
    ],
    "hamster": [
        "A hamster's cheek pouches stretch back to its shoulders.",
        "The name hamster comes from a German word linked to hoarding.",
        "Hamsters can run several kilometres on a wheel in a single night.",
        "Hamsters don't see far, so they rely on smell and whiskers.",
        "Hamsters' front teeth never stop growing.",
        "Hamsters are mostly active at dusk and at night.",
    ],
    "monkey": [
        "Japanese macaques bathe in hot springs in winter to keep warm.",
        "Young Japanese macaques have been seen rolling snowballs, seemingly just for fun.",
        "Japanese macaques live further north than any other wild monkeys.",
        "Monkeys groom each other to stay clean, and also to make friends and keep them.",
        "Some macaques on the Japanese island of Koshima wash sweet potatoes before eating them.",
        "Macaques store food in their cheek pouches, a bit like hamsters do.",
        "Most monkeys have tails and apes don't, but some macaques hardly have one either.",
    ],
    "owl": [
        "Owls can turn their heads up to about 270 degrees.",
        "Owls can't roll their eyes. They're tube-shaped and fixed in place.",
        "Many owls fly almost silently, thanks to soft fringes on their feathers.",
        "A group of owls is called a parliament.",
        "The tufts on an owl's head aren't its ears.",
        "Burrowing owls live underground and are often awake during the day.",
    ],
    "turtle": [
        "A turtle's shell is part of its skeleton, so it can't climb out of it.",
        "Turtles have been around for more than 200 million years.",
        "For many turtles, the warmth of the nest decides if the babies are male or female.",
        "Sea turtles can find their way using Earth's magnetic field.",
        "Turtles don't have teeth. They have a tough beak instead.",
        "Leatherback turtles can dive deeper than 1,000 metres.",
    ],
})

SCIENCE = [
    "A day on Venus is longer than its year.",
    "Sunlight takes about 8 minutes and 20 seconds to reach you.",
    "Neutron stars are so dense that a teaspoon of one would weigh billions of tonnes.",
    "Octopuses have three hearts and blue blood.",
    "Bananas are slightly radioactive, because they contain potassium. They're perfectly safe.",
    "Honey found in ancient tombs has lasted thousands of years without spoiling.",
    "Jupiter's Great Red Spot is a storm wider than Earth.",
    "Sharks existed before trees did.",
    "A bolt of lightning can be about five times hotter than the surface of the Sun.",
    "The footprints on the Moon could last for millions of years. There's no wind to erase them.",
    "Your body has roughly as many bacterial cells as human ones.",
    "Saturn is less dense than water.",
    "Bamboo is a grass, and some kinds can grow close to a metre in a day.",
    "Olympus Mons on Mars is about two and a half times as tall as Everest above sea level.",
    "The Eiffel Tower can grow by around 15 cm in summer, because metal expands in heat.",
]

WORDS = [
    ("Petrichor", "The pleasant smell of rain on dry ground."),
    ("Defenestrate", "To throw someone or something out of a window."),
    ("Sonder", "The realisation that every stranger has a life as full as yours."),
    ("Apricity", "The warmth of the sun in winter."),
    ("Borborygmus", "The rumbling sound your stomach makes."),
    ("Limerence", "The dizzy, obsessive feeling of having a crush."),
    ("Susurrus", "A soft whispering or rustling sound."),
    ("Kerfuffle", "A fuss or commotion, usually over something small."),
    ("Phosphene", "The lights you see when you press on your closed eyes."),
    ("Aglet", "The little plastic or metal tip on a shoelace."),
    ("Tsundoku", "Japanese: buying books and letting them pile up unread."),
    ("Lollygag", "To waste time or dawdle. Highly recommended right now."),
    ("Ultracrepidarian", "Someone who gives opinions on things they know nothing about."),
    ("Hygge", "Danish: a feeling of cosy, contented comfort."),
    ("Zugzwang", "A position, often in chess, where any move makes things worse."),
]

RIDDLES = [
    ("What has to be broken before you can use it?", "An egg."),
    ("I'm tall when I'm young and short when I'm old. What am I?", "A candle."),
    ("What gets wetter the more it dries?", "A towel."),
    ("What has hands but can't clap?", "A clock."),
    ("What has many keys but can't open a single lock?", "A piano."),
    ("The more you take, the more you leave behind. What are they?", "Footsteps."),
    ("What can travel around the world while staying in a corner?", "A stamp."),
    ("What has a neck but no head?", "A bottle."),
    ("What goes up but never comes down?", "Your age."),
    ("What can you catch but not throw?", "A cold."),
    ("I have cities but no houses, and rivers but no water. What am I?", "A map."),
    ("What belongs to you, but other people use it more?", "Your name."),
    ("What has one eye but can't see?", "A needle."),
    ("What comes once in a minute, twice in a moment, but never in a thousand years?", "The letter M."),
    ("What can fill a room but takes up no space?", "Light."),
    ("What has teeth but can't bite?", "A comb."),
]

TRIVIA = [   # question, options, index of the right one
    ("Which planet has the shortest day?", ["Earth", "Jupiter", "Mars"], 1),
    ("How many hearts does an octopus have?", ["1", "2", "3"], 2),
    ("What is the smallest country in the world?", ["Monaco", "Vatican City", "Malta"], 1),
    ("Which language has the most native speakers?", ["English", "Spanish", "Mandarin"], 2),
    ("What is the hardest natural material?", ["Diamond", "Quartz", "Iron"], 0),
    ("Which ocean is the largest?", ["Atlantic", "Indian", "Pacific"], 2),
    ("What does the 'www' in a web address stand for?", ["World Wide Web", "Wide Web World", "Web Wide World"], 0),
    ("Which animal's fingerprints look a lot like a human's?", ["Koala", "Panda", "Sloth"], 0),
    ("How many bones does an adult human usually have?", ["186", "206", "226"], 1),
    ("Which gas do plants take in to make food?", ["Oxygen", "Nitrogen", "Carbon dioxide"], 2),
    ("What is Python, the programming language, named after?", ["A snake", "Monty Python", "A Greek myth"], 1),
    ("Which is the only mammal that can truly fly?", ["Bat", "Flying squirrel", "Colugo"], 0),
]

JOKES = [
    ("Why do programmers prefer dark mode?", "Because light attracts bugs."),
    ("Why did the scarecrow win an award?", "He was outstanding in his field."),
    ("What do you call a fish with no eyes?", "A fsh."),
    ("Why don't skeletons fight each other?", "They don't have the guts."),
    ("What do you call a bear with no teeth?", "A gummy bear."),
    ("Why did the developer go broke?", "They used up all their cache."),
    ("What do you call a sleeping dinosaur?", "A dino-snore."),
    ("Why was the maths book sad?", "It had too many problems."),
    ("How do you organise a space party?", "You planet."),
    ("Why did the bicycle fall over?", "It was two-tired."),
    ("What's a frog's favourite drink?", "Croak-a-Cola."),
    ("What do you call cheese that isn't yours?", "Nacho cheese."),
    ("Why can't your nose be 12 inches long?", "Because then it would be a foot."),
    ("How does a penguin build its house?", "Igloos it together."),
    ("What did the ocean say to the beach?", "Nothing, it just waved."),
    ("There are 10 kinds of people in the world.", "Those who know binary, and those who don't."),
]

RATHER = [
    ("Always have a tiny cloud above your head", "Always hear quiet theme music"),
    ("Talk to animals", "Speak every human language"),
    ("Have a pet dragon the size of a cat", "Have a cat the size of a dragon"),
    ("Only whisper", "Only shout"),
    ("Pause time for 10 seconds", "Rewind time by 10 seconds"),
    ("Have spaghetti for hair", "Sweat maple syrup"),
    ("Live in a treehouse", "Live in a submarine"),
    ("Never have a slow computer again", "Never have a slow queue again"),
    ("Hop everywhere", "Waddle everywhere"),
    ("Be able to fly, but only 1 metre up", "Be invisible, but only when nobody's looking"),
    ("Fight one horse-sized duck", "Fight 100 duck-sized horses"),
    ("Always be 10 minutes early", "Never have to wait for anyone"),
]

EMOJI = [
    ("🦁👑", "The Lion King"), ("🧊🚢💔", "Titanic"), ("🐠🔍", "Finding Nemo"),
    ("🕷️👨", "Spider-Man"), ("👻🚫", "Ghostbusters"), ("🏠🎈👴", "Up"),
    ("🐀👨‍🍳", "Ratatouille"), ("🦖🏞️", "Jurassic Park"), ("🧙‍♂️💍🌋", "The Lord of the Rings"),
    ("❄️👭⛄", "Frozen"), ("🌧️🐱🐶", "Raining cats and dogs"), ("🍰🚶", "A piece of cake (or a cakewalk!)"),
    ("🐘🚪", "The elephant in the room"), ("⏰💸", "Time is money"),
]

STRETCH = [
    "Roll your shoulders backwards five times. Slowly.",
    "Gently tilt one ear towards your shoulder for 10 seconds, then swap sides.",
    "Reach both arms up high, like you're picking fruit.",
    "Make fists, then spread your fingers wide. Five times.",
    "Circle your wrists five times each way.",
    "Stand up, shake out your legs, and sit back down if you must.",
    "Squeeze your shoulder blades together for five seconds, then let go.",
    "Unclench your jaw and drop your shoulders. Yes, you.",
]

WATER = [
    "I brought you some water. Well, the idea of water. 💧",
    "Sip break! Three big sips. I'll wait. 💧",
    "When did you last drink something? Go on, have a sip. 💧",
]

# ---- more of everything ----------------------------------------------------
for _pet, _facts in {
    "dog": [
        "Dalmatian puppies are born white. Their spots appear over the next few weeks.",
        "A dog's sense of smell is thousands of times more sensitive than yours.",
        "Newfoundlands have webbed feet, which makes them great swimmers.",
        "Dogs often twitch in their sleep, and they're probably dreaming.",
        "Bloodhounds can follow a scent trail that's several days old.",
        "Yawns can be contagious between people and their dogs.",
    ],
    "cat": [
        "A cat's collarbone floats free, which helps it squeeze through tight gaps.",
        "A slow blink from a cat is a sign of trust. Try blinking back.",
        "Cats walk by moving both legs on one side, then both on the other. So do camels and giraffes.",
        "A cat's whiskers are roughly as wide as its body, so they help it judge gaps.",
        "House cats can sprint at close to 48 km/h.",
        "Cats sweat through their paws.",
    ],
    "bunny": [
        "Rabbits sometimes purr when they're content, by gently grinding their teeth.",
        "A rabbit can turn each ear on its own to listen in two directions.",
        "Rabbits are most active at dawn and dusk.",
        "Wild European rabbits live in groups of burrows called warrens.",
        "Hares are born furry with open eyes, but baby rabbits are born bald and blind.",
        "Rabbits rub their chins on things to claim them. Your desk is mine now.",
    ],
    "fox": [
        "Baby foxes are called kits or cubs.",
        "Grey foxes can climb trees.",
        "Foxes make dozens of different sounds, including a very loud scream.",
        "Red foxes live on more continents than almost any other wild meat-eater.",
        "Foxes leap high and pounce nose-first to catch prey under the snow.",
        "Fennec foxes are the smallest foxes, and weigh about as much as a bag of flour or two.",
    ],
    "penguin": [
        "Penguins floating together in the water are called a raft.",
        "Emperor penguins can dive deeper than 500 metres.",
        "Little penguins, the smallest kind, stand only about 33 cm tall.",
        "Penguins lose and replace all their feathers in one go. It's called a catastrophic moult.",
        "Parents and chicks find each other in huge crowds by their calls.",
        "Penguins slide on their bellies to save energy. It's called tobogganing.",
    ],
    "frog": [
        "Most frogs have teeth, but only on the top jaw.",
        "Some frogs can jump more than 20 times their own body length.",
        "Frogs shed their skin regularly, and usually eat it. Waste not, want not.",
        "The smallest frogs in the world are about the size of a housefly.",
        "A group of baby frogs starts out as frogspawn, which can hold thousands of eggs.",
        "Male Darwin's frogs carry their tadpoles in their vocal sacs.",
    ],
}.items():
    ANIMAL[_pet] += _facts

SCIENCE += [
    "The Moon drifts about 3.8 cm further from Earth every year.",
    "Mars has sunsets that look blue.",
    "Wombats do cube-shaped poos.",
    "Astronauts can grow a few centimetres taller in space.",
    "Botanically, bananas are berries but strawberries aren't.",
    "The International Space Station goes around Earth about 16 times a day.",
    "There are more possible chess games than atoms in the observable universe.",
    "Tardigrades have survived being exposed to open space.",
    "Venus spins the opposite way to most planets, so the Sun rises in the west there.",
    "Sound travels more than four times faster in water than in air.",
    "Your stomach replaces its lining every few days.",
    "Hot water can sometimes freeze faster than cold water. Scientists still argue about why.",
    "Trees in a forest can be linked underground through networks of fungi.",
    "A cumulus cloud can weigh around 500 tonnes.",
    "One of Saturn's moons, Enceladus, sprays water into space.",
    "Butterflies taste with their feet.",
    "The Sun holds about 99.8% of all the mass in the solar system.",
    "Sea otters hold hands while they sleep, so they don't drift apart.",
    "Voyager 1, launched in 1977, is the most distant human-made object.",
    "Your brain uses about a fifth of your body's energy.",
]
WORDS += [
    ("Gobbledygook", "Language that's so complicated it means nothing."),
    ("Quixotic", "Wildly idealistic and not very practical."),
    ("Mellifluous", "Sweet and smooth to listen to."),
    ("Discombobulated", "Confused and a bit thrown off."),
    ("Serendipity", "Finding something good without looking for it."),
    ("Ephemeral", "Lasting only a very short time."),
    ("Flibbertigibbet", "A chatty, flighty person."),
    ("Bumfuzzle", "To confuse or fluster someone."),
    ("Nibling", "A word for a niece or nephew."),
    ("Crepuscular", "Active at dawn and dusk, like rabbits."),
    ("Halcyon", "Calm, peaceful and happy, often said of the past."),
    ("Snollygoster", "A clever person with no principles."),
    ("Psithurism", "The sound of wind in the trees."),
    ("Fika", "Swedish: a break for coffee, cake and a chat."),
    ("Collywobbles", "A nervous, fluttery feeling in your stomach."),
    ("Schadenfreude", "German: enjoying someone else's bad luck."),
    ("Verisimilitude", "The appearance of being true or real."),
    ("Taradiddle", "A small lie, or pretentious nonsense."),
    ("Komorebi", "Japanese: sunlight filtering through leaves."),
    ("Bibliophile", "Someone who loves books."),
]
RIDDLES += [
    ("What has a thumb and four fingers but isn't alive?", "A glove."),
    ("What has legs but doesn't walk?", "A table."),
    ("What runs but never walks?", "Water."),
    ("What gets bigger the more you take away?", "A hole."),
    ("What has words but never speaks?", "A book."),
    ("What can you keep after giving it to someone?", "Your word."),
    ("What has a head and a tail but no body?", "A coin."),
    ("What is full of holes but still holds water?", "A sponge."),
    ("What kind of room has no doors or windows?", "A mushroom."),
    ("What breaks when you say its name?", "Silence."),
    ("I follow you all day but vanish in the dark. What am I?", "Your shadow."),
    ("What has four wheels and flies?", "A rubbish truck."),
    ("What is always in front of you but can't be seen?", "The future."),
    ("What has lots of ears but can't hear?", "A field of corn."),
    ("What building has the most stories?", "A library."),
    ("What gets sharper the more you use it?", "Your brain."),
    ("What starts with T, ends with T and has T in it?", "A teapot."),
    ("Which word is spelled wrong in every dictionary?", "Wrong."),
]
TRIVIA += [
    ("Which planet is famous for its bright rings?", ["Venus", "Saturn", "Mercury"], 1),
    ("What is the largest animal ever known?", ["Blue whale", "Elephant", "Megalodon"], 0),
    ("How many strings does a standard guitar have?", ["5", "6", "8"], 1),
    ("What is the capital of Australia?", ["Sydney", "Melbourne", "Canberra"], 2),
    ("Which is the closest star to Earth?", ["Sirius", "The Sun", "Polaris"], 1),
    ("What is the chemical symbol for gold?", ["Au", "Ag", "Go"], 0),
    ("How many squares are on a chessboard's 8 by 8 grid?", ["48", "64", "81"], 1),
    ("Which country gave the Statue of Liberty to the US?", ["Italy", "Britain", "France"], 2),
    ("How many legs does a lobster have, counting its claws?", ["6", "8", "10"], 2),
    ("What do you call a baby kangaroo?", ["Joey", "Kit", "Cub"], 0),
    ("Which desert is the largest hot desert?", ["Gobi", "Sahara", "Kalahari"], 1),
    ("How many bits are in a byte?", ["4", "8", "16"], 1),
]
JOKES += [
    ("Why did the coffee file a police report?", "It got mugged."),
    ("What do you call a factory that makes okay products?", "A satisfactory."),
    ("Why don't eggs tell jokes?", "They'd crack each other up."),
    ("What did one wall say to the other?", "I'll meet you at the corner."),
    ("Why did the computer go to the doctor?", "It had a virus."),
    ("What do you call a fake noodle?", "An impasta."),
    ("Why did the golfer bring two pairs of trousers?", "In case he got a hole in one."),
    ("What do you get when you cross a snowman and a vampire?", "Frostbite."),
    ("Why are elevator jokes so good?", "They work on many levels."),
    ("How do trees get online?", "They log in."),
    ("What did the zero say to the eight?", "Nice belt."),
    ("Why did the cookie go to the doctor?", "It felt crumby."),
    ("What do you call a dog magician?", "A labracadabrador."),
    ("Why do bees have sticky hair?", "They use honeycombs."),
    ("What's orange and sounds like a parrot?", "A carrot."),
    ("Why was the JavaScript developer sad?", "They didn't Node how to Express themselves."),
    ("What did the left eye say to the right eye?", "Between us, something smells."),
    ("Why did the tomato turn red?", "It saw the salad dressing."),
    ("How does the Moon cut its hair?", "Eclipse it."),
    ("I told my computer I needed a break.", "Now it won't stop sending me KitKats."),
]
RATHER += [
    ("Have a personal chef", "Have a personal driver"),
    ("Live without music", "Live without films"),
    ("Explore space", "Explore the deep ocean"),
    ("Have a tail", "Have cat ears"),
    ("Know how every story ends", "Never be able to rewatch anything"),
    ("Breathe underwater", "Walk through walls"),
    ("Only eat breakfast food", "Only eat desserts"),
    ("Meet your great-grandparents", "Meet your great-grandchildren"),
    ("Always have perfect Wi-Fi", "Always have a full battery"),
    ("Work four long days", "Work six short days"),
    ("Have three arms", "Have eyes in the back of your head"),
    ("Be the funniest person in the room", "Be the smartest person in the room"),
    ("Have a robot butler", "Have a talking pet"),
    ("Live in the mountains", "Live by the sea"),
]
EMOJI += [
    ("🐼🥋", "Kung Fu Panda"), ("🤖❤️🌱", "WALL-E"), ("🦈🏖️😱", "Jaws"),
    ("👽🚲🌕", "E.T."), ("🍫🏭", "Charlie and the Chocolate Factory"), ("🧞‍♂️🪔", "Aladdin"),
    ("🚗⚡🏁", "Cars"), ("👠🎃🕛", "Cinderella"), ("🦇🧑", "Batman"),
    ("🐝🎬", "Bee Movie"), ("🐒🍌👑🏙️", "King Kong"), ("🧸🤠🚀", "Toy Story"),
    ("🥚🐣🐔❓", "Which came first, the chicken or the egg?"), ("🐦🐦🪨", "Two birds with one stone"),
    ("🔥🐉🎓", "How to Train Your Dragon"), ("🐺🌙", "Howling at the moon"),
]
EMOJI += [
    ("🧜‍♀️🌊", "The Little Mermaid"), ("🐘👂🎪", "Dumbo"), ("🧛🏰", "Dracula"), ("👸🍎💤", "Snow White"),
    ("🌹👹👸", "Beauty and the Beast"), ("🦸‍♂️🦸‍♀️👶", "The Incredibles"),
    ("🏴‍☠️🌴🚢", "Pirates of the Caribbean"), ("👩‍🚀🌌🕳️", "Interstellar"), ("🧒🏠🎄", "Home Alone"),
    ("🌪️👠🦁", "The Wizard of Oz"), ("🐇🕳️👧", "Alice in Wonderland"), ("🕰️🚗⚡", "Back to the Future"),
    ("👦⚡🪄", "Harry Potter"), ("🍎📅👨‍⚕️🚫", "An apple a day keeps the doctor away"), ("🐦⏰🪱", "The early bird catches the worm"),
    ("🐱👅❓", "Cat got your tongue?"), ("🧊🔨", "Breaking the ice"), ("🌶️🥔", "A hot potato"),
    ("💡💭", "A bright idea"), ("🐟🚫💧", "A fish out of water"), ("👀🍎", "The apple of my eye"),
    ("🥧☁️", "Pie in the sky"), ("🐴🎁👄", "Don't look a gift horse in the mouth"), ("🌙🚶", "Moonwalk"),
]
RIDDLES += [
    ("What goes around the world but stays in a corner?", "A stamp."),
    ("What can you catch but never throw?", "A cold."),
    ("What goes up and down but never moves?", "A staircase."),
    ("What has cities but no houses, and rivers but no water?", "A map."),
    ("What has a bed but never sleeps, and a mouth but never eats?", "A river."),
    ("What goes up when the rain comes down?", "An umbrella."),
    ("Which five-letter word gets shorter when you add two letters?", "Short."),
]
TRUTH = [   # statement, is it true, why
    ("A group of flamingos is called a flamboyance.", True, "It suits them."),
    ("Lightning never strikes the same place twice.", False, "Tall buildings get hit many times a year."),
    ("To a botanist, bananas are berries.", True, "Strawberries aren't, though."),
    ("Goldfish forget everything after three seconds.", False, "They can remember things for months."),
    ("You can see the Great Wall of China from the Moon.", False, "It's far too narrow to spot from there."),
    ("An octopus has three hearts.", True, "Two for the gills and one for everything else."),
    ("People only use 10% of their brain.", False, "Scans show we use all of it."),
    ("On Venus, one full spin takes longer than a year.", True, "It spins once in 243 Earth days and circles the Sun in 225."),
    ("Bats are blind.", False, "They can all see, and some see very well."),
    ("Wombats do cube-shaped poos.", True, "The only animal known to."),
    ("There were sharks before there were trees.", True, "By tens of millions of years."),
    ("Bulls get angry when they see red.", False, "They can't see red well. It's the waving that bothers them."),
    ("Scotland's national animal is the unicorn.", True, "It has been a Scottish symbol for centuries."),
    ("Sound travels faster in water than in air.", True, "More than four times faster."),
    ("Ostriches bury their heads in the sand.", False, "They lower their heads to the ground to tend their eggs."),
    ("Wild penguins live at the North Pole.", False, "Nearly all of them live south of the equator."),
    ("The Eiffel Tower gets taller in summer.", True, "Heat makes the iron expand by several centimetres."),
    ("Water always boils at 100°C.", False, "High up a mountain it boils at a lower temperature."),
    ("Chameleons mostly change colour to hide.", False, "It's mostly about mood, temperature and showing off."),
    ("To a botanist, a tomato is a fruit.", True, "It grows from a flower and holds the seeds."),
]
STRETCH += [
    "Look up at the ceiling, then down at your lap. Slowly, three times.",
    "Interlace your fingers and push your palms away from you.",
    "Lift your heels, then your toes. Ten times.",
    "Sit up tall, then twist gently to look over each shoulder.",
    "Straighten one leg under the desk and hold it for five seconds. Now the other.",
    "Shrug your shoulders up to your ears, hold, and drop them.",
    "Give yourself a hug and lean forward a little. Ahh.",
    "Walk to the nearest window and back. I'll guard your seat.",
]
WATER += [
    "Your glass misses you. Go and see it. 💧",
    "Refill time! It counts as a walk, too. 💧",
    "Even cacti need a drink sometimes. 💧",
    "Water first, then coffee. Deal? 💧",
    "A sip for you, a splash for me. 💧",
]

GRIM = re.compile(
    r"kill|dead|death|die[sd]?\b|dying|crash|attack|bomb|war\b|wars\b|battle|massacre|murder|"
    r"assassin|execut|terror|shoot|shot|gun|troops|army|militar|militant|invasion|invad|siege|"
    r"genocide|earthquake|tsunami|disaster|sank|sinks|sinking|explo|fire\b|flood|epidemic|"
    r"pandemic|hostage|rebel|coup|imprison|prison|convict|arrest|suicide|slave|holocaust|nazi|"
    r"victim|injur|casualt|collaps|derail|hijack|famine|riot|violen|abus|rape|surrender|armed|"
    r"conflict|occup|persecut|exile|missile|nuclear|weapon|wreck|hurricane|typhoon|cyclone|fatal|"
    r"perish|lost with|abduct|kidnap|protest|depose|behead|burn|poison|\bbody|bodies|corpse|remains|extinct|crime|\btrial|hanged", re.I)


def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "desktop-buddy/1.0", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=12) as r:
        return json.loads(r.read(4_000_000))


def web_url(u):
    return u if isinstance(u, str) and u.startswith(("https://", "http://")) else None


CRUDE = re.compile(
    r"sodom|\bsex|\bgay\b|\blesbian|\bslur|\bbrothel|\bincest|\bpee(?:ing)?\b|\bpoop|\bkinky|\blingerie|\bracial|\bsexual|\bnude|naked|porn|\bboob|breast|penis|testic|vagina|\bass\b|\btits?\b|\bshit|\bfuck|\bdamn|"
    r"bitch|whore|hooker|prostitut|strip club|\bdrunk|cocaine|heroin|\bdrugs?\b|\bfart|\bracis|\bgod\b|"
    r"jesus|\bnun\b|priest|muslim|jewish|abortion|\bcult\b|divorc|funeral|cancer|disease|detained|\bban(?:ned|s)?\b|"
    r"\bobes|\bfat\b|erotic|orgasm|condom|\bblind\b|cremat|coffin|grave\b|amputat|anti-apartheid", re.I)


def nice(*texts):
    return not any(GRIM.search(t) or CRUDE.search(t) for t in texts)


def plain(markup):
    """Turn a scrap of HTML into plain text."""
    markup = re.sub(r"<(style|script)\b.*?</\1>", "", markup, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", markup))).strip()


def in_parallel(job, items, workers=4):
    """Run job on every item, skipping any that fail."""
    def safe(i):
        try:
            return job(i)
        except Exception:
            return None
    with ThreadPoolExecutor(workers) as pool:
        return [x for x in pool.map(safe, items) if x]


# Each of these returns a list of items shaped like the built-in lists above.

def feed(url):
    """Read an RSS or Atom feed as a list of (title, link, age in days)."""
    atom = "{http://www.w3.org/2005/Atom}"
    req = urllib.request.Request(url, headers={"User-Agent": "desktop-buddy/1.0"})
    with urllib.request.urlopen(req, timeout=12) as res:
        root = ET.fromstring(res.read(8_000_000))
    rows = [(i.findtext("title"), i.findtext("link"), i.findtext("pubDate")) for i in root.iter("item")]
    for e in root.iter(atom + "entry"):
        link = e.find(atom + "link")
        rows.append((e.findtext(atom + "title"), link.get("href") if link is not None else None,
                     e.findtext(atom + "published") or e.findtext(atom + "updated")))
    out = []
    for title, link, when in rows:
        try:
            when = datetime.fromisoformat(when) if when[:4].isdigit() else parsedate_to_datetime(when)
            age = (datetime.now(timezone.utc) - when).total_seconds() / 86400
        except (TypeError, ValueError):
            continue
        if title and web_url((link or "").strip()):
            out.append((plain(title), link.strip(), age))
    return out


ABOUT_AI = re.compile(
    r"\bA\.?I\b|\bAIs\b|\bAGI\b|\bLLMs?\b|\bGPT|ChatGPT|OpenAI|Anthropic|Claude|Gemini|DeepMind|Copilot|Llama|"
    r"Mistral|DeepSeek|Qwen|Grok|\bxAI\b|Nvidia|Hugging ?Face|chatbot|neural|machine learning|deep learning|"
    r"language model|\bagentic\b|\bAI-", re.I)
AI_SITES = (   # name, feed, how many days back, which titles to keep (None for all), and whether it's an AI lab's own
    # Anthropic has no feed of its own, so this one is made by volunteers from its news page.
    ("Anthropic", "https://raw.githubusercontent.com/Olshansk/rss-feeds/main/feeds/feed_anthropic_news.xml", 10, None, True),
    ("OpenAI", "https://openai.com/news/rss.xml", 10, None, True),
    ("Google DeepMind", "https://deepmind.google/blog/rss.xml", 10, None, True),
    ("Google", "https://blog.google/technology/ai/rss/", 10, None, True),
    ("Mistral", "https://mistral.ai/rss.xml", 10, None, True),
    ("Meta", "https://engineering.fb.com/category/ai-research/feed/", 14, None, True),
    ("Hugging Face", "https://huggingface.co/blog/feed.xml", 7, None, False),
    ("AWS", "https://aws.amazon.com/about-aws/whats-new/recent/feed/", 7, re.compile(r"Bedrock|AgentCore|\bAI\b"), False),
    ("TechCrunch", "https://techcrunch.com/category/artificial-intelligence/feed/", 5, ABOUT_AI, False),
    ("The Verge", "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml", 7, ABOUT_AI, False),
    ("Ars Technica", "https://arstechnica.com/ai/feed/", 7, ABOUT_AI, False),
    ("MIT Technology Review", "https://www.technologyreview.com/topic/artificial-intelligence/feed", 7, ABOUT_AI, False),
    ("Wired", "https://www.wired.com/feed/tag/ai/latest/rss", 5, ABOUT_AI, False),
    ("The Guardian", "https://www.theguardian.com/technology/artificialintelligenceai/rss", 4, ABOUT_AI, False),
)
HACKER_NEWS = "Hacker News"
LABS = {name for name, *_, lab in AI_SITES if lab}
NOT_NEWS = re.compile(r"podcast|\| (?:Letters?|Episode|Ep) ?|\bdeals?\b|coupon|promo code", re.I)
# A lab's own title about a new model: "Introducing Claude Opus 5.6", or "Gemini 4 Argon: Built to ..."
MODEL = (r"\b(?:Claude(?: [A-Z][a-z]+)?|GPT|Gemini(?: [A-Z][a-z]+)?|Gemma|Llama|Mistral(?: [A-Z][a-z]+)?|Grok|DeepSeek|Qwen)[ -]?"
         r"[Vv]?\d[\d.]*\w?")
LAUNCH = re.compile(rf"\b(?:introducing|announcing|meet|launch\w*|releas\w+|unveil\w*)\b.*{MODEL}|{MODEL}.*\bnow available|"
                    rf"^{MODEL}(?: [A-Z][\w.]*){{0,2}}(?:[:.]|$)", re.I)
COMMON = set("about after again against also amid amazon another been before being best biggest build built could does down every from "
             "gets have help helps here how into its just like made make makes making more most much need needs never next over says "
             "should some than that their them then there these they thing things this those through using want wants week what when "
             "where which while will with without work world would year years your model models agent agents tool tools intelligence "
             "artificial tech company companies introducing announcing launches launch new first the and for are was you not but can "
             "now all why who has had his her out off one two".split())
# Names that turn up in so many headlines that sharing one says little
NAMES = {"anthr", "claud", "opena", "chatg", "gpt", "googl", "gemin", "deepm", "mistr", "micro", "nvidi", "deeps", "amazo", "apple", "llm", "llms"}


class Story(NamedTuple):
    """One piece of news. Its first field is the title, like every other item."""
    title: str
    link: str
    by: str              # who it's from
    at: float            # when it came out
    sites: int = 1       # how many places cover it
    points: int = 0      # on Hacker News
    major: bool = False
    titles: tuple = ()   # every headline for it

    def age(self):
        return (time.time() - self.at) / 86400

    def note(self):
        days = (date.today() - date.fromtimestamp(self.at)).days
        when = "today" if days < 1 else "yesterday" if days == 1 else f"{days} days ago"
        return f"{self.by} · {when}" + (f" · {self.sites} sources" if self.sites > 1 else "")

    def rank(self):
        """Smaller is better: today's before older ones, and within a day the biggest first."""
        age = self.age()
        reports = self.sites - (self.points > 0)          # Hacker News links to things, so its points count instead
        return (0 if age < 1 else 1 if age < 3 else 2, -(reports + min(self.points / 600, 2) + 3 * self.major), -self.at)


def gist(title):
    """The words that say what a headline is about, cut short so "exports" and "export" match."""
    return {w[:5] for w in re.findall(r"[a-z0-9][a-z0-9.]*[a-z0-9]", title.lower())
            if w not in COMMON and (len(w) > 3 or re.search(r"\d", w) or w in ("law", "war", "eu", "uk"))} - NAMES


def same_story(a, b):
    both = len(a & b)
    return both >= 2 and both / max(1, min(len(a), len(b))) >= (0.6 if both == 2 else 0.45)


def merge(found):
    """Join headlines about the same thing from different places into one story, and sort them, best first."""
    groups = []
    for s in sorted(found, key=lambda s: (s.by not in LABS, s.by == HACKER_NEWS, s.at)):      # a lab's own words lead
        words = gist(s.title)
        group = next((g for g in groups if any(s.link == i.link or same_story(words, w) and abs(s.at - i.at) < 4 * 86400
                                               for i, w in g)), None)
        if group:
            group.append((s, words))
        else:
            groups.append([(s, words)])
    out = []
    for g in groups:
        lead, sites, points = g[0][0], len({i.by for i, _ in g}), max(i.points for i, _ in g)
        major = lead.by in LABS and bool(LAUNCH.search(lead.title)) or sites >= 4
        out.append(lead._replace(sites=sites, points=points, major=major, titles=tuple(dict.fromkeys(i.title for i, _ in g))))
    return sorted(out, key=Story.rank)


def get_ai():
    """AI news from the labs, news sites and Hacker News, best first."""
    now = time.time()

    def site(source):
        name, url, days, keep, _ = source
        return [Story(t, u, name, now - max(age, 0) * 86400) for t, u, age in feed(url)
                if age <= days and len(t) < 200 and (keep is None or keep.search(t)) and not NOT_NEWS.search(t)][:15]

    def hacker_news(words):
        got = fetch_json(f"https://hn.algolia.com/api/v1/search_by_date?tags=story&query={words}&hitsPerPage=60"
                         f"&numericFilters=points%3E60,created_at_i%3E{int(now) - 4 * 86400}")
        return [Story(html.unescape(h["title"]), web_url(h.get("url")) or f"https://news.ycombinator.com/item?id={int(h['objectID'])}",
                      HACKER_NEWS, h["created_at_i"], points=int(h["points"]))
                for h in got["hits"] if ABOUT_AI.search(h["title"])]
    jobs = [lambda s=s: site(s) for s in AI_SITES] + [lambda w=w: hacker_news(w) for w in ("AI", "Claude", "OpenAI", "LLM")]
    found = [i for group in in_parallel(lambda job: job(), jobs, 6) for i in group]
    return merge({(i.by, key(i)): i for i in found}.values())


def remember(week, stories):
    """Add today's stories to the week's, joining what's already there, and drop anything older than a week."""
    week = list(week)
    for s in stories:
        same = next((i for i, w in enumerate(week) if w.link == s.link or set(w.titles or (w.title,)) & set(s.titles or (s.title,))), None)
        if same is None:
            week.append(s)
        else:
            w = week[same]
            week[same] = w._replace(sites=max(w.sites, s.sites), points=max(w.points, s.points), major=w.major or s.major,
                                    titles=tuple(dict.fromkeys((*w.titles, *s.titles))))
    return [s for s in week if s.age() < 7]


# Opinion columns, interviews and tips: fine on a normal day, but not among the biggest stories of a week
NOT_BIG = re.compile(r"^[‘“'\"]| \| |^(?:how to|why|\d+ (?:ways|tips|things))\b", re.I)


def top_of_week(week, count=10):
    """The week's biggest stories, with at most two from the same place. A lab's own news wins a tie."""
    out = []
    for s in sorted(week, key=lambda s: (s.rank()[1], s.by not in LABS, -s.at)):
        if s.age() < 7 and not NOT_BIG.search(s.title) and sum(o.by == s.by for o in out) < 2:
            out.append(s)
    return out[:count]


def get_releases(tools):
    """The newest finished version of each GitHub project, if it's from the last ten days."""
    def newest(tool):
        repo, out = tool["repo"], []
        for title, link, age in feed(f"https://github.com/{repo}/releases.atom"):
            package, _, version = title.rpartition("==")
            number = re.fullmatch(r"v?(\d+(?:\.\d+)+)", version.strip())
            if number and package in ("", repo.split("/")[1]) and age <= 10:
                out.append(([int(n) for n in number[1].split(".")], link, time.time() - age * 86400))
        if out:
            number, link, at = max(out)
            return Story(f"{tool['name']} {'.'.join(map(str, number))} is out", link, "GitHub", at)
        return None
    return in_parallel(newest, tools)


def tidy_tools(saved):
    """GitHub projects to follow, [{"name", "repo"}], from the settings file, without anything unusable."""
    return [{"name": str(t.get("name") or t["repo"].split("/")[1])[:30], "repo": t["repo"]}
            for t in (saved if isinstance(saved, list) else [])
            if isinstance(t, dict) and re.fullmatch(r"[\w.-]+/[\w.-]+", str(t.get("repo", "")))][:10]


ARTICLE_SITES = (   # edited publications, most of them on Medium, and how many days back to look
    ("Towards AI", "https://pub.towardsai.net/feed", 14),
    ("Data Science Collective", "https://medium.com/feed/data-science-collective", 21),
    ("AI Advances", "https://ai.gopubby.com/feed", 14),
    ("Generative AI", "https://generativeai.pub/feed", 14),
    ("AI in Plain English", "https://ai.plainenglish.io/feed", 14),
    ("Level Up Coding", "https://levelup.gitconnected.com/feed", 14),
    ("AIGuys", "https://medium.com/feed/aiguys", 45),
    ("Google Cloud", "https://medium.com/feed/google-cloud", 14),
    ("Netflix TechBlog", "https://netflixtechblog.com/feed", 45),
    ("Pinterest Engineering", "https://medium.com/feed/pinterest-engineering", 45),
    ("Towards Data Science", "https://towardsdatascience.com/feed/", 14),
    ("Machine Learning Mastery", "https://machinelearningmastery.com/feed/", 21),
    ("Sebastian Raschka", "https://magazine.sebastianraschka.com/feed", 45),
    ("Simon Willison", "https://simonwillison.net/atom/entries/", 30),
    ("Latent Space", "https://www.latent.space/feed", 14),
    ("KDnuggets", "https://www.kdnuggets.com/feed", 14),
)
MEDIUM = "Medium"            # its topic pages, where anyone can post, so other sites come first
LEARNING_SITES = (   # good engineering blogs, read only for the person's own learning topics
    ("LangChain", "https://www.langchain.com/blog/rss.xml", 120),
    ("Hugging Face", "https://huggingface.co/blog/feed.xml", 90),
    ("Hamel Husain", "https://hamel.dev/index.xml", 365),
    ("Eugene Yan", "https://eugeneyan.com/rss/", 365),
    ("GitHub", "https://github.blog/engineering/feed/", 90),
    ("Sourcegraph", "https://sourcegraph.com/blog/rss.xml", 200),
    ("Embrace The Red", "https://embracethered.com/blog/index.xml", 365),
    ("Trail of Bits", "https://blog.trailofbits.com/feed/", 150),
    ("Martin Fowler", "https://martinfowler.com/feed.atom", 150),
    ("Microservices.io", "https://microservices.io/feed.xml", 200),
    ("ByteByteGo", "https://blog.bytebytego.com/feed", 90),
    ("InfoQ", "https://feed.infoq.com/", 30),
    ("ITNEXT", "https://itnext.io/feed", 30),
    ("The New Stack", "https://thenewstack.io/feed/", 30),
    ("Google Testing", "https://testing.googleblog.com/feeds/posts/default", 365),
    ("Neo4j", "https://neo4j.com/blog/feed/", 90),
    ("HashiCorp", "https://www.hashicorp.com/blog/feed.xml", 90),
    ("Cloudflare", "https://blog.cloudflare.com/rss/", 60),
    ("AWS Architecture", "https://aws.amazon.com/blogs/architecture/feed/", 90),
    ("AWS Compute", "https://aws.amazon.com/blogs/compute/feed/", 90),
    ("AWS Containers", "https://aws.amazon.com/blogs/containers/feed/", 90),
    ("AWS Database", "https://aws.amazon.com/blogs/database/feed/", 90),
    ("AWS DevOps", "https://aws.amazon.com/blogs/devops/feed/", 90),
    ("AWS Machine Learning", "https://aws.amazon.com/blogs/machine-learning/feed/", 60),
)
AI_TOPICS = tuple((name, re.compile(words, re.I)) for name, words in (   # the first match wins
    ("RAG & search", r"\bRAG\b|retrieval|\bvector (?:search|database|store|db)|knowledge graph|rerank"),
    ("Coding with AI", r"claude code|\bcodex\b|copilot|\bcursor\b|vibe.?cod|\bAI (?:coding|code)\b|coding agent"),
    ("AI agents", r"\bagents?\b|\bagentic\b|\bMCP\b|agentops|langgraph|\bharness\b|tool.?calling"),
    ("Prompts & context", r"\bprompt(?:s|ing)?\b|context (?:engineering|window|caching)"),
    ("LLMs", r"\bLLMs?\b|language models?|\bGPT|ChatGPT|\bClaude\b|Gemini|Llama\b|DeepSeek|Qwen|Mistral|transformers?\b|attention\b.*\bGPU|"
             r"fine.?tun|\bLoRA\b|\bRLHF\b|tokeni[sz]|\bAI judge|reasoning model|\bembeddings?\b|\bvLLM\b|ollama"),
    ("Machine learning", r"machine learning|deep learning|neural|reinforcement learning|diffusion model|computer vision|gradient|"
                         r"\bPyTorch\b|\bMLOps\b|\bSHAP\b"),
    ("AI", r"\bA\.?I\b|\bAGI\b|\bGenAI\b|OpenAI|Anthropic|DeepMind"),
))
HYPE = re.compile(
    r"make money|passive income|side hustle|\brich\b|earn(?:ed|ing)? \$|\$\d+ ?(?:/|a |per )|\bSEO\b|resume|you.?re missing|illegal to know|"
    r"mind.?blow|insane|game.?chang|will replace you|\bfree (?:AI )?(?:tools|courses|prompts)|^\W*\d+ .*\b(?:tools|websites|prompts|books|courses)\b|"
    r"\bcertif|\bexam\b|development company|\bvs\.? .*(?:suite|antivirus)|\[AINews\]|#\w+|changed? my life|\bstocks?\b|trading", re.I)


NOT_A_LESSON = re.compile(     # company news, adverts and job posts
    r"newsletter|\braises\b|\bseries [A-E]\b|^(?:introducing|announcing)\b|available|now supports|webinar|top sessions|\bjobs? in\b|"
    r"\btop \d+ .*compan", re.I)


class Learning:
    """What the person wants to learn: [{"name", "words", "tags"}], where the first topic that fits a title wins.

    A title fits when it has any of the words. "agent + sandbox" needs both. Tags are Medium topic pages to read too.
    """

    def __init__(self, topics=()):
        self.topics = [(t["name"], [[self.whole(w) for w in words.split("+")] for words in t["words"]]) for t in topics]
        self.names = [name for name, _ in self.topics]
        self.tags = list(dict.fromkeys(tag for t in topics for tag in t["tags"]))

    @staticmethod
    def tidy(saved):
        """Topics from the settings file, without anything unusable."""
        out = []
        for t in saved if isinstance(saved, list) else []:
            if isinstance(t, dict) and str(t.get("name", "")).strip():
                words, tags = ([str(i).strip() for i in t.get(k) or [] if str(i).strip(" +")] for k in ("words", "tags"))
                out.append({"name": str(t["name"]).strip()[:40], "words": words or [str(t["name"]).strip()],
                            "tags": [i.lower() for i in tags if re.fullmatch(r"[A-Za-z0-9-]+", i)]})
        return out[:20]

    @staticmethod
    def whole(words):
        return re.compile(r"\b" + r"[\s-]+".join(re.escape(w) for w in words.split()) + r"(?:s|es)?\b", re.I)

    def topic(self, title):
        if HYPE.search(title) or NOT_A_LESSON.search(title):
            return None
        return next((name for name, ways in self.topics if any(all(w.search(title) for w in way) for way in ways)), None)


def ai_topic(title):
    """Which AI topic an article is about, or None if it isn't, or if it's hype."""
    if HYPE.search(title):
        return None
    return next((name for name, words in AI_TOPICS if words.search(title)), None)


def get_articles(learning=Learning()):
    """In-depth articles about AI and what the person is learning, as (title, link, "topic · publication")."""
    def site(source):
        name, url, days = source
        about = learning.topic if source not in ARTICLE_SITES else lambda title: learning.topic(title) or ai_topic(title)
        found = [(t, u.split("?source=")[0], about(t)) for t, u, age in feed(url) if age <= days and 20 < len(t) < 180]
        return [(t, u, f"{topic} · {name}") for t, u, topic in found if topic and nice(t)][:12]
    sites = list(ARTICLE_SITES)
    if learning.names:
        sites += [*LEARNING_SITES, *((MEDIUM, f"https://medium.com/feed/tag/{tag}", 30) for tag in learning.tags)]
    articles = [i for group in in_parallel(site, sites, 6) for i in group]
    return list({key(i): i for i in articles}.values())


def get_topic(name):
    """Recent headlines about one of the person's own topics, as (headline, link, publisher)."""
    q = quote(f"{name} when:4d")
    out = []
    for title, link, age in feed(f"https://news.google.com/rss/search?q={q}&hl=en&gl=US&ceid=US:en"):
        text, _, publisher = title.rpartition(" - ")
        if 20 < len(text) < 200 and age <= 5:
            out.append((text, link, publisher))
    return out[:25]


def get_today():
    out = []
    base = "https://en.wikipedia.org/api/rest_v1/feed/onthisday/"
    for section in ("selected", "events"):
        for e in fetch_json(f"{base}{section}/{time.strftime('%m/%d')}").get(section, []):
            text = re.sub(r"\s*\([^)]*(?:pictured|depicted)[^)]*\)", "", e.get("text", ""))
            if not text or not nice(text) or len(text) > 240:
                continue
            pages = e.get("pages") or [{}]
            url = pages[0].get("content_urls", {}).get("desktop", {}).get("page")
            out.append((f"{e.get('year')}: {text}", web_url(url)))
        if len(out) >= 25:
            break
    return out


def get_dyk():
    """Wikipedia's recent 'Did you know' entries."""
    got = fetch_json("https://en.wikipedia.org/w/api.php?action=parse&page=Wikipedia:Recent_additions"
                     "&redirects=1&prop=text&format=json&formatversion=2")
    out = []
    for item in re.findall(r"<li[^>]*>(.*?)</li>", got["parse"]["text"], re.S):
        m = re.match(r"(?:\.\.\.|…)\s*that\s+(.+?)\?", plain(item))
        text = re.sub(r"\s*\([^)]*pictured[^)]*\)", "", m[1]) if m else ""
        if text and nice(text) and 30 < len(text) <= 200:
            out.append(text[0].upper() + text[1:] + ".")
    return out[:200]


def get_jokes():
    first = fetch_json("https://icanhazdadjoke.com/search?limit=30&page=1")
    pages = list(range(1, int(first.get("total_pages", 1)) + 1))
    out = []
    for got in in_parallel(lambda n: fetch_json(f"https://icanhazdadjoke.com/search?limit=30&page={n}"),
                           random.sample(pages, min(5, len(pages))), 2):
        for j in got.get("results", []):
            text = " ".join(j["joke"].split())
            setup, mark, punch = text.partition("? ")
            if mark and nice(text) and len(setup) < 160 and 2 < len(punch) < 120:
                out.append((setup + "?", punch))
    return out


def get_riddles():
    """Two open riddle collections: nkilm/riddles-api (MIT) and Hypersniper/riddles_v1 (Apache 2.0)."""
    def first():
        got = fetch_json("https://raw.githubusercontent.com/nkilm/riddles-api/HEAD/data/riddles.json")
        rows = got if isinstance(got, list) else next(iter(got.values()))
        return [(d["riddle"], d["answer"]) for d in rows]

    def second():
        rows = []
        for start in range(0, 500, 100):
            got = fetch_json("https://datasets-server.huggingface.co/rows?dataset=Hypersniper%2Friddles_v1"
                             f"&config=default&split=train&offset={start}&length=100")
            rows += [r["row"] for r in got.get("rows", [])]
        return [(d["instruction"], d["answer"]) for d in rows]

    out, seen = [], set()
    for q, a in (pair for rows in in_parallel(lambda get: get(), (second, first), 2) for pair in rows):
        q, a = " ".join(str(q).split()), " ".join(str(a).split())
        same = re.sub(r"what am i|who am i|what is it|[^a-z0-9]", "", q.lower())
        if same in seen or not (15 < len(q) < 220 and 0 < len(a) < 80) or len(a.split()) > 10 or not nice(q, a):
            continue
        if re.search(r"^(?:\S+\s+){3,}(?:(?:An?|The)\s\S.*|[A-Z][a-z]+\.?)$", a):
            continue                         # a hint got glued to the front of the answer
        seen.add(same)
        out.append((q[0].upper() + q[1:], a[0].upper() + a[1:]))
    return out


DARK = re.compile(
    r"\b(?:him|her|he|she|them|they)\b|\bno (?:finger|thumb|leg|arm|eye|ear|teeth)|thumb|steroid|snort|gender|lover|addict|\bstung\b|\bkicked\b|\bpunched\b|slapped|boiling|sharpener|\bafrican?\b|\bslum\b|kitty litter|depress|anxiety|noose|guillotine|decapit|\bhung\b|tortur|\brob\b|pregnan|cannibal|\beat (?:a |your )?(?:human|dog|cat)|"
    r"\blose (?:a|an|your|both|all)\b.*\b(?:leg|arm|limb|eye|finger|parent|mom|mum|dad|child|famil)|paraly|jail|\bdeaf|"
    r"\bmute\b|blood|vomit|puke|urin|\btoilet|hitler|stalin|homeless|starv|drown|stab|lynch|crippl|retard|"
    r"\bcheat on|\bmake out|\bhook up|\bmarry your|one night|virgin|strip|\bboner|\bpimp|\bsmoke|\bweed\b|"
    r"\balcohol|\bbeer\b|\bterminal|\bAIDS\b|\bHIV\b|\bSTD|coma\b|\bshark attack|\beaten\b|\bhang\b|suffocat|"
    r"\bknife|\bbeaten|\bhate\b|\bhomo|\btrans\b|\bblack\b|\bwhite\b|\basian|\bracist|\bpolitic|trump|obama|"
    r"\bugly|\bbroken? (?:your|a) |\bbreak (?:your|a) |\bamput|\bgenital|\bballs\b|\bnipple|\bbutt\b|\btesti", re.I)


def get_rather():
    """Two collections: tasksource/wouldyourather, which has real votes, as
    (a, b, % who chose a), and itsbrunodev/party-game-sentences (MIT), as (a, b)."""
    def voted():
        req = urllib.request.Request("https://huggingface.co/datasets/tasksource/wouldyourather/resolve/main/all_unique.csv",
                                     headers={"User-Agent": "desktop-buddy/1.0"})
        with urllib.request.urlopen(req, timeout=20) as res:
            rows = csv.DictReader(io.StringIO(res.read(4_000_000).decode("utf-8", "replace")))
            return [(d["option_a"], d["option_b"], int(d["votes_a"]), int(d["votes_b"])) for d in rows]

    def party():
        return [(a, b, 0, 0) for a, b in fetch_json("https://raw.githubusercontent.com/itsbrunodev/"
                                                    "party-game-sentences/HEAD/src/json/would-you-rather.json")]
    out = {}
    for a, b, for_a, for_b in (row for rows in in_parallel(lambda get: get(), (voted, party), 2) for row in rows):
        a, b = (re.sub(r"^to ", "", " ".join(x.split()).rstrip(".?!")) for x in (a, b))
        if 3 < len(a) < 60 and 3 < len(b) < 60 and nice(a, b) and not DARK.search(a) and not DARK.search(b):
            a, b = a[0].upper() + a[1:], b[0].upper() + b[1:]
            votes = for_a + for_b
            out.setdefault(key((a,)), (a, b, round(100 * for_a / votes)) if votes >= 100 else (a, b))
    return list(out.values())


def wiki(search, limit=20):
    """Random Wikipedia articles matching a search, as (title, first sentence, link)."""
    time.sleep(1.5)                          # Wikipedia asks for a slow, steady pace
    got = fetch_json("https://en.wikipedia.org/w/api.php?action=query&format=json&formatversion=2"
                     "&generator=search&gsrsort=random&prop=extracts%7Cinfo&inprop=url&exintro=1&explaintext=1"
                     f"&exsentences=1&exlimit=20&gsrlimit={limit}&gsrsearch={quote(search)}")
    out = []
    for p in got.get("query", {}).get("pages", []):
        text = p.get("extract", "")
        while (shorter := re.sub(r"\s*\([^()]*\)", "", text)) != text:
            text = shorter                   # drop Latin names and pronunciations
        text = " ".join(text.split())
        if 45 < len(text) < 240 and text.endswith(".") and nice(p["title"], text) \
                and not p["title"].startswith("List of"):
            out.append((p["title"], text, web_url(p.get("fullurl"))))
    return out


# What best friends bring, in this order
GIFTS = {
    "dog": (("🎾", "a tennis ball"), ("🦴", "my second-best bone"), ("🧦", "a sock I found")),
    "cat": (("🧶", "a ball of yarn"), ("🪶", "a feather"), ("📦", "a really good box")),
    "bunny": (("🥕", "a carrot"), ("🍀", "a lucky clover"), ("🌷", "a tulip")),
    "fox": (("🍁", "a maple leaf"), ("🫐", "some berries"), ("🍂", "an autumn leaf")),
    "penguin": (("❄️", "a snowflake"), ("🐟", "a fish"), ("🪨", "my nicest pebble")),
    "frog": (("🪷", "a water lily"), ("🍄", "a mushroom"), ("🌧️", "a bit of rain")),
    "panda": (("🎋", "some bamboo"), ("🍡", "a sweet dumpling"), ("🌸", "a blossom")),
    "redpanda": (("🍎", "an apple"), ("🌰", "a chestnut"), ("🍵", "a cup of tea")),
    "hamster": (("🌻", "a sunflower"), ("🥜", "a peanut"), ("🧀", "a bit of cheese")),
    "owl": (("📖", "a good book"), ("🌙", "a piece of the night"), ("🖋️", "a pen")),
    "turtle": (("🐚", "a shell"), ("🥬", "some lettuce"), ("⭐", "a star")),
    "monkey": (("🍌", "a banana"), ("🥥", "a coconut"), ("🍠", "a washed sweet potato")),
}

SPECIES = {
    "dog": 'hastemplate:"Infobox dog breed"',
    "cat": 'hastemplate:"Infobox cat breed"',
    "bunny": 'incategory:"Rabbit breeds"',
    "fox": 'incategory:"Vulpes|Foxes"',
    "penguin": 'incategory:"Penguins"',
    "frog": "intitle:frog hastemplate:Speciesbox",
    "panda": 'incategory:"Giant pandas|Individual giant pandas"',
    "redpanda": 'intitle:"red panda"',
    "hamster": "intitle:hamster hastemplate:Speciesbox",
    "owl": "intitle:owl hastemplate:Speciesbox",
    "turtle": "intitle:turtle hastemplate:Speciesbox",
    "monkey": 'hastemplate:Speciesbox insource:/genus *= *(Macaca|Cercopithecus|Ateles|Saimiri|Cebus|Sapajus|Papio|Colobus)/',
}


def get_science():
    """New science and space stories, as (headline, link)."""
    out = []
    try:
        req = urllib.request.Request("https://www.sciencedaily.com/rss/strange_offbeat.xml",
                                     headers={"User-Agent": "desktop-buddy/1.0"})
        with urllib.request.urlopen(req, timeout=12) as res:
            for i in ET.fromstring(res.read(4_000_000)).iter("item"):
                out.append((i.findtext("title", "").strip(), web_url(i.findtext("link", "").strip())))
    except Exception as e:
        print("science news unavailable:", e)
    for a in fetch_json("https://api.spaceflightnewsapi.net/v4/articles/?limit=30").get("results", []):
        out.append((a["title"].strip(), web_url(a["url"])))
    return [(t, u) for t, u in out if t and u and nice(t) and len(t) < 160]


def get_catfacts():
    out = []
    for f in fetch_json("https://catfact.ninja/facts?limit=300&max_length=180").get("data", []):
        text = " ".join(f["fact"].split())
        if len(text) > 50 and nice(text):
            out.append(text)
    return out


def get_words():
    """The past year of Wiktionary's words of the day, one page per month."""
    out, year, month = [], date.today().year, date.today().month
    for _ in range(12):
        name = f"{year}/{date(year, month, 1):%B}"
        year, month = (year, month - 1) if month > 1 else (year - 1, 12)
        time.sleep(1.5)
        try:
            page = fetch_json("https://en.wiktionary.org/w/api.php?action=parse&prop=text&format=json&formatversion=2"
                              f"&redirects=1&page=Wiktionary:Word_of_the_day/Archive/{name}")["parse"]["text"]
        except Exception:
            continue
        for body in page.split('id="WOTD-rss-title"')[1:]:
            word = re.match(r"[^>]*>(.*?)</", body, re.S)
            meaning = re.search(r'id="WOTD-rss-description".*?<li[^>]*>(.*?)(?:</li>|<ul|<ol|<dl)', body, re.S)
            if not word or not meaning:
                continue
            w, m = plain(word[1]), plain(meaning[1])
            while (cut := re.sub(r"^\([^)]*\)\s*", "", m)) != m:       # drop labels like "(rhetoric)"
                m = cut
            if w and 8 < len(m) < 200 and nice(w, m):
                out.append((w[0].upper() + w[1:], m[0].upper() + m[1:]))
    return out


TRIVIA_TURN = threading.Lock()


def opentdb(topic, kind):
    """Questions from Open Trivia DB, which allows one request every 5 seconds."""
    with TRIVIA_TURN:
        try:
            got = fetch_json(f"https://opentdb.com/api.php?encode=url3986&category={topic}&{kind}")
        except Exception:
            got = {}
        time.sleep(6)
    return [(unquote(q["question"]), unquote(q["correct_answer"]), [unquote(o) for o in q["incorrect_answers"]])
            for q in got.get("results", [])]


def get_trivia():
    out = []
    for topic in (9, 17, 22, 27):            # general, nature, geography, animals
        for text, answer, wrong in opentdb(topic, "amount=20&difficulty=easy&type=multiple"):
            options = sorted([answer] + wrong[:2])
            if nice(text, *options) and len(text) <= 160 and max(map(len, options)) <= 40:
                out.append((text, options, options.index(answer)))
    return out


def get_truth():
    out = []
    for topic in (9, 17, 22, 27):            # general, nature, geography, animals
        out += [(text, answer == "True") for text, answer, _ in opentdb(topic, "amount=15&type=boolean")
                if nice(text) and len(text) <= 160]
    return out


class Feeds:
    """Collects fresh things from the internet in the background.

    What it finds is saved, so it keeps growing and still works offline.
    """
    DAILY = {"dyk": get_dyk, "joke": get_jokes, "riddles": get_riddles, "votes": get_rather,
             "cat": get_catfacts, "words": get_words, "trivia": get_trivia, "truth": get_truth,
             "science": get_science}
    DAILY.update({f"meet {pet}": (lambda q=q: wiki(q)) for pet, q in SPECIES.items()})
    WEEKLY = {"riddles": 500, "votes": 1000, "words": 150}      # big, slow-changing, and the least to expect
    KEEP = 1500

    def __init__(self, path=None):
        self.path, self.busy = path, False
        self.news, self.ai, self.news_at, self.articles_at = [], [], 0, 0
        self.ai_at, self.week = 0, []        # when the AI news last arrived, and all of it from the past week
        self.tools, self.releases = [], []
        self.today, self.today_on = [], None
        self.wanted, self.by_topic, self.topics_busy = [], {}, False
        self.learning = Learning()
        self.pool, self.got = {}, {}         # saved items, and the day each source last worked
        try:
            with open(path) as f:
                saved = json.load(f)
            self.pool = {k: [tuple(i) if isinstance(i, list) else i for i in v]
                         for k, v in saved["pool"].items() if k in self.DAILY}
            self.got = dict(saved["got"])
            self.week = [Story(*i[:7], titles=tuple(i[7])) for i in saved.get("week", [])]
        except (OSError, TypeError, ValueError, KeyError, AttributeError, IndexError):
            pass

    def more(self, name):
        """Everything found online for this topic, without doubles."""
        found = [i for i in self.pool.get(name, []) if nice(i if isinstance(i, str) else f"{i[0]} {i[1]}")]
        return list({key(i): i for i in found}.values())

    def refresh(self):
        self.refresh_topics()
        if not self.busy:
            self.busy = True
            threading.Thread(target=self._load, daemon=True).start()

    @property
    def topics(self):
        """Stories for all chosen topics, as (headline, link, "topic · publisher")."""
        return [(text, link, f"{name} · {by}") for name in self.wanted
                for text, link, by in self.by_topic.get(name, (0, []))[1]]

    def refresh_topics(self):
        """Fetch any chosen topic that's new or more than half an hour old."""
        if self.topics_busy:
            return
        self.topics_busy = True

        def work():
            try:
                while True:
                    stale = [n for n in list(self.wanted) if time.time() - self.by_topic.get(n, (0,))[0] > 1800]
                    if not stale:
                        break
                    old = self.by_topic.get(stale[0], (0, []))[1]
                    try:
                        found = get_topic(stale[0])
                    except Exception as e:
                        print("a topic is unavailable:", e)
                        found = old
                    self.by_topic[stale[0]] = (time.time(), found)
            finally:
                self.topics_busy = False
        threading.Thread(target=work, daemon=True).start()

    def _load(self):
        day, changed = date.today().isoformat(), []

        def news():
            if time.time() - self.news_at > 1800:
                self.news_at = time.time()
                found = get_ai()
                if found:
                    self.ai, self.ai_at, self.week = found, time.time(), remember(self.week, found)
                    changed.append("week")
                else:
                    self.news_at = 0         # offline, so try again next time
                self.releases = get_releases(self.tools) if self.tools else []

        def articles():
            if time.time() - self.articles_at > 2 * 3600:
                self.articles_at = time.time()
                self.news = get_articles(self.learning) or self.news

        def today():
            if self.today_on != day:
                self.today = []
                self.today, self.today_on = get_today(), day

        def daily(name):
            last = self.got.get(name)
            # A small haul means one of its sources was down, so try again the next day.
            wait = 7 if len(self.pool.get(name, [])) >= self.WEEKLY.get(name, math.inf) else 1
            if last and (date.today() - date.fromisoformat(last)).days < wait:
                return
            found = self.DAILY[name]()
            if found:
                old = self.pool.get(name, [])
                seen = {key(i) for i in old}
                keep = 120 if name == "science" else self.KEEP       # science news gets old
                self.pool[name] = (old + [i for i in found if key(i) not in seen])[-keep:]
                self.got[name] = day
                changed.append(name)

        def attempt(job):
            try:
                job()
            except Exception as e:
                print("a source is unavailable:", e)
        try:
            # One at a time for Wikipedia, a few at once for the rest.
            slow = [n for n in self.DAILY if n in ("dyk", "words") or n.startswith("meet ")]

            def wikipedia():
                for job in [today] + [lambda n=n: daily(n) for n in slow]:
                    attempt(job)
            jobs = [news, articles, wikipedia] + [lambda n=n: daily(n) for n in self.DAILY if n not in slow]
            with ThreadPoolExecutor(4) as pool:
                list(pool.map(attempt, jobs))
            if changed:
                self.save()
        finally:
            self.busy = False

    def save(self):
        if self.path:
            try:
                with open(self.path + ".tmp", "w") as f:
                    json.dump({"pool": self.pool, "got": self.got, "week": self.week}, f)
                os.replace(self.path + ".tmp", self.path)
            except OSError as e:
                print("couldn't save what I found:", e)


def key(item):
    """What makes an item the same as another: its first text, ignoring case and end marks."""
    return (item if isinstance(item, str) else item[0]).lower().strip(" .?!")


def old_key(saved):
    """Read history saved by earlier versions, which stored the whole item."""
    try:
        return key(ast.literal_eval(saved))
    except (ValueError, SyntaxError, IndexError, AttributeError, TypeError):
        return saved


class Bag:
    """Hands out random items and remembers them, even after a restart.

    Fresh online items come first, then fresh backup ones. Nothing repeats
    until both run out, and then the older half comes back first.
    """

    def seen(self, name, text):
        return key(text) in self.used.get(name, ())

    def note(self, name, *texts):
        """Remember these as used, without picking them."""
        used = self.used.setdefault(name, [])
        used += [key(t) for t in texts if key(t) not in used]
        del used[:-1000]
        self.save()

    def __init__(self, path=None):
        self.path, self.used = path, {}
        try:
            with open(path) as f:
                self.used = {str(k): [old_key(str(i)) for i in v] for k, v in json.load(f).items()}
        except (OSError, TypeError, ValueError, AttributeError):
            pass

    def pick(self, name, *lists):
        """Something new from the first list that has it."""
        used = self.used.setdefault(name, [])
        lists = [list(items) for items in lists]
        for _ in range(2):
            seen = set(used)
            fresh = next((f for f in ([i for i in items if key(i) not in seen] for items in lists) if f), None)
            if fresh:
                break
            # Seen everything: forget the older half of what's on offer.
            offered = {key(i) for items in lists for i in items}
            current = [u for u in used if u in offered]
            old = set(current[:max(1, len(current) // 2)])
            used[:] = [u for u in used if u not in old]
        choice = random.choice(fresh)
        used.append(key(choice))
        del used[:-1000]
        self.save()
        return choice

    def save(self):
        if not self.path:
            return
        try:
            with open(self.path + ".tmp", "w") as f:
                json.dump(self.used, f)
            os.replace(self.path + ".tmp", self.path)
        except OSError as e:
            print("couldn't save history:", e)
