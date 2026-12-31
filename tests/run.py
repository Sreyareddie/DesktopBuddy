#!/usr/bin/env python3
"""Runs every test at once, in about a minute. Pets will appear on your screen while it runs."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
JOBS = ["basics.py", "corner.py", "windows.py", "work.py", "news.py", "extras.py", "friends.py", "habits.py", "games.py catch", "games.py hoops",
        "activities.py ai brief topics news today dyk animal science word", "activities.py riddle trivia joke rather emoji stretch water",
        "activities.py scramble number odd truth", "minigames.py cups", "minigames.py flies", "minigames.py pairs quick", "minigames.py copy", "minigames.py yarn", "minigames.py carrots", "minigames.py ice bamboo", "minigames.py race", "activities.py breathe", "activities.py eyes treat", "activities.py catch hide", "activities.py hoops"]
env = {k: v for k, v in os.environ.items() if k not in ("BUDDY_SCALE", "GDK_SCALE")}
running = [(j, subprocess.Popen([sys.executable, *j.split()], cwd=HERE, env=env, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)) for j in JOBS]
failed = []
for job, p in running:
    try:
        out = p.communicate(timeout=100)[0]
    except subprocess.TimeoutExpired:
        p.kill()
        out = p.communicate()[0] + "  FAIL  took too long\n"
    if p.returncode:
        failed.append(job)
    print(f"{'FAILED' if p.returncode else 'passed'}  {job}")
    if p.returncode or "-v" in sys.argv:
        print(out)
print("\nAll passed." if not failed else f"\n{len(failed)} failed: {', '.join(failed)}")
sys.exit(bool(failed))
