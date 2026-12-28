# Desktop Buddy

Every 20 minutes a different cartoon pet has something for you: tech news, a fun fact, a game or a tiny break.

- Start: `python3 buddy.py`
- When it's time, a pet's face waits at the bottom right. Click it and the pet comes over,
  or point at it and click the × to skip this one
- The face stays hidden while Do Not Disturb is on
- Call a pet over now: run the same command again
- Click the pet: another item, with a different pet (during Treats & Pats, clicking pats it)
- Right-click the pet or bubble: settings, pause, quit
- Click the star on a bubble to save it. Saved items, your topics and Friends are in settings
- Or right-click the Desktop Buddy icon in the app menu for the same windows
- Hearts (pats, treats, games, breaks) unlock outfits. Sounds are off until you switch them on
- Play now (in settings or the app icon's right-click menu) starts any activity straight away
- Or from a terminal, also while it's running: `python3 buddy.py --kind hoops`

Fresh content comes from the internet: Hacker News, Wikipedia, Wiktionary, Open Trivia DB,
icanhazdadjoke, two open riddle collections (nkilm/riddles-api and Hypersniper/riddles_v1), tasksource/wouldyourather, itsbrunodev/party-game-sentences, catfact.ninja,
ScienceDaily and Spaceflight News. AI news comes from TechCrunch, The Verge, Ars Technica, OpenAI, Google,
Hugging Face and Hacker News, and shows up most often. News refreshes about every half hour,
"On this day" and the rest once a day. The lists in `content.py` are a backup, used once you've seen everything online or when you're offline.

- `found.json`: everything collected so far
- `history.json`: what you've already seen (delete it to start fresh)
- `saved.json`, `progress.json`: starred items, and hearts, breaks and puzzles
- `settings.json`: your settings and topics

Your topics are sent to Google News to find stories.

## Working on it

- `buddy.py`: the app. `pets.py`: drawings. `content.py`: everything pets say, and where it comes from. `sounds.py`: sounds
- `python3 tests/run.py`: runs all tests in under a minute (pets will pop up on your screen). Add `-v` for details
- Needs Ubuntu with GNOME, Python 3, GTK 3, Pillow and pycairo
