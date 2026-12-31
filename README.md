# Desktop Buddy

A cartoon pet for your Linux desktop. Every 20 minutes a different one turns up with something for you: AI news, a fun fact, a riddle, a quick game or a tiny break.

![The twelve pets: dog, cat, bunny, fox, penguin, frog, panda, red panda, hamster, owl, turtle and a monkey hugging its toy](docs/pets.png)

It stays out of your way. When it's time, a small pet face waits in the bottom right corner, and the pet only comes over if you click it.

![A fox asking a riddle, a panda with a solved trivia question and an owl ready to play basketball](docs/bubbles.png)

## What the pets bring

| | |
|---|---|
| **Read** | AI news, a daily AI brief, the week in AI, a daily lesson, AI articles, topics you choose, on this day, did you know, animal facts, space and science, word of the day |
| **Puzzles and laughs** | Riddles, trivia, jokes, would you rather, guess the emoji, word scramble, what comes next, odd one out, true or false |
| **Rest** | Breathing, eye break, tiny stretch, water nudge |
| **Play** | Catch, basketball, treats and pats, hide and seek, three cups, fly snack, seed memory, copy me, quick quiz, yarn chase, carrot catch, ice slide, bamboo stack, slow race |

## Install

You need Ubuntu with the GNOME desktop. It has been tested on Ubuntu 26.04 with Python 3.14.

1. Install what it needs:

   ```sh
   sudo apt install git python3-gi gir1.2-gtk-3.0 python3-pil python3-cairo
   ```

2. Download it:

   ```sh
   git clone https://github.com/Sreyareddie/DesktopBuddy.git
   cd DesktopBuddy
   ```

3. Start it:

   ```sh
   python3 buddy.py
   ```

4. If you like it, add it to your app menu. With `--login` it also starts when you log in:

   ```sh
   python3 install.py --login
   ```

   Leave out `--login` to add only the menu icon. If you move the folder later, run this again.

**To uninstall,** quit the app, run `python3 install.py --remove`, then delete the folder.

## Using it

| To do this | Do this |
|---|---|
| Call the pet over | Click the face in the corner |
| Skip this one | Point at the face and click the × |
| Get something else, from another pet | Click the pet |
| Save an item for later | Click the star on its bubble |
| Open settings, pause or quit | Right-click the pet or its bubble |
| Start any activity now | Choose **Play now** in settings |
| Open saved items, topics or friends | Use settings, or right-click the app menu icon |

- **Presenting?** Turn on Do Not Disturb and the corner face stays hidden.
- **Friends:** pats, treats, games, puzzles and breaks earn hearts, and hearts unlock outfits. Each pet also remembers its own: a friend (5 hearts) greets you with a hop, a good friend (15) with a trick, and a best friend (30) sometimes brings a gift. A friendship grows by up to 5 hearts a day. On the **Friends** page, click a pet to call it over.
- **Streaks:** days in a row with a break. A weekend off doesn't end one.
- **Hide and seek:** the pet peeks in from any side of the screen, and gets faster each time. Catch it three times to win.
- **Habits:** every pet has its own. The cat dozes off if you leave it waiting, the penguin slides in on its belly, the hamster stuffs its cheeks, and the turtle hides in its shell until you're friends. The rest are for you to find. Now and then two pets come together.
- **Special days:** pets wish you a happy new year, throw a small party for a streak of days with a break, and celebrate your birthday if you add it under **Friends**.
- **Games:** every pet has one of its own. Only the monkey does the three cups, and only the frog eats flies. **Play now** shows whose game it is, and brings that pet.
- **Sounds** are off until you switch them on in settings.
- **From a terminal:** `python3 buddy.py --kind hoops` starts basketball, even if the app is already running. `python3 buddy.py --help` lists the rest.

## Work mode

Work mode keeps pets out of the way on weekdays, during hours you choose. It's off until you switch it on in settings. Pets then come once an hour at most, bring only news, facts and rest breaks, and leave after two. Puzzles and games come back after work, and **Play now** always works.

![The pets in ties, some with glasses, at their laptops, each with something of its own, and the dog arriving with a briefcase](docs/work.png)

At work, pets wear a tie and bring a laptop and something of their own. They loosen up in the last hour, and skip the tie on Fridays.

## Keeping up with AI

- **AI news** starts with today's biggest stories. Reports of the same story are joined, and the more places cover it, the higher it goes.
- **AI brief:** on weekdays, the corner face says "Your AI brief" at an hour you choose in settings (9 am to begin with). Go below 5 am to choose **At login**, for the first time you're at the computer that day. Click it for the top five stories, and click a story to read it.
- **Week in AI:** on Fridays from 3 pm, the ten biggest stories of the past week in one list, including ones you've seen. The app collects them while it runs, so the first week may be short.
- **Big news alerts:** when an AI lab launches a new model, or at least four places cover the same story, the face says "Big AI news". That happens twice a day at most, and you can switch it off in settings.

All of these wait while you're on Do Not Disturb. To also see new versions of your tools in the brief, add their GitHub projects to `settings.json` while the app is closed:

```json
"tools": [{"name": "Django", "repo": "django/django"}]
```

## Learning topics

Learning something? Add it to `settings.json` while the app is closed, and AI articles will start with it:

```json
"learn": [
  {"name": "Databases", "words": ["postgres", "sql", "index + query"], "tags": ["postgresql"]}
]
```

- **words:** an article fits if its title has any of these. `index + query` needs both.
- **tags:** Medium topic pages to read as well. Anyone can post there, so other sites come first.
- If an article fits several topics, the first one in the list gets it.

**My topics** shows the list, and you can remove topics there.

### Daily lesson

Once you have learning topics, a pet brings one article a day as a lesson, starting with the topic you've read least about. If you open it, you get a question about that topic on a later day. **My topics** shows how each one is going.

The questions are your own. Put them in a file called `questions.json` in the app's folder, under the same topic names, and restart the app. Without it, you still get the articles.

```json
{
  "Databases": [
    {"q": "What does an index speed up?", "right": "Finding rows",
     "wrong": ["Adding rows", "Deleting tables"], "why": "Writes get a little slower in return."}
  ]
}
```

## Your data

There is no account. Your settings, saved items and progress stay in files in the app's folder:

| File | What it holds |
|---|---|
| `settings.json` | Settings, topics, learning topics, tools and your birthday |
| `saved.json` | Starred items |
| `progress.json` | Hearts, friendships, gifts, breaks and puzzles |
| `history.json` | What you've already seen. Delete it to start fresh |
| `found.json` | Items downloaded so far, and the past week's AI stories |
| `lessons.json` | How far you are with each learning topic |
| `questions.json` | Your own questions, if you add any |

The app goes online to fetch new items. If you add topics, they are sent to Google News as searches. Learning topics are matched on your computer, and only their `tags` are requested from Medium.

## Where the content comes from

- **AI news:** OpenAI, Google, Google DeepMind, Mistral, Meta, Hugging Face, AWS, TechCrunch, The Verge, Ars Technica, MIT Technology Review, Wired, The Guardian and Hacker News. Anthropic has no feed, so its news comes through [one kept by volunteers](https://github.com/Olshansk/rss-feeds)
- **AI articles:** Medium publications such as Towards AI, Data Science Collective, AI Advances and Level Up Coding, plus Towards Data Science, Machine Learning Mastery, Sebastian Raschka, Simon Willison, Latent Space and KDnuggets. Only titles about agents, RAG, prompts, LLMs, coding with AI, machine learning or AI in general get through
- **Learning topics:** also engineering blogs such as LangChain, GitHub, Hugging Face, AWS, Martin Fowler, ByteByteGo, InfoQ and Google Testing, plus the Medium topic pages you choose
- **Other news:** ScienceDaily, Spaceflight News, and Google News for your topics
- **Facts and words:** Wikipedia, Wiktionary and catfact.ninja
- **Puzzles and laughs:** Open Trivia DB, icanhazdadjoke, nkilm/riddles-api, Hypersniper/riddles_v1, tasksource/wouldyourather and itsbrunodev/party-game-sentences

News refreshes about every half hour, and articles every two hours. The app makes up its own number patterns, scrambles and most odd-one-out puzzles. When you're offline, or have seen everything, the pets use the lists built into `content.py`.

## Working on the code

| File | What it does |
|---|---|
| `buddy.py` | The app: windows, movement and games |
| `pets.py` | Draws the pets and their outfits |
| `office.py` | Work clothes, laptops and desk things |
| `content.py` | What the pets say, and where it comes from |
| `lessons.py` | Keeps track of the daily lessons |
| `puzzles.py` | Word scrambles, number patterns and odd one out |
| `sounds.py` | Makes the sounds |
| `install.py` | Adds and removes the menu icon and login start |

Run the tests with `python3 tests/run.py`. They take about a minute, and pets will pop up on your screen. Add `-v` for details.

## License

No license has been chosen yet.
