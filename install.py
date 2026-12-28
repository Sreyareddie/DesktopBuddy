#!/usr/bin/env python3
"""Adds Desktop Buddy to the app menu.

python3 install.py            add the menu icon
python3 install.py --login    also start it when you log in
python3 install.py --remove   take both away again (your settings stay)
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
CONFIG = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
MENU = os.path.join(DATA, "applications", "desktop-buddy.desktop")
LOGIN = os.path.join(CONFIG, "autostart", "desktop-buddy.desktop")
PAGES = {"play": "Play now", "saved": "Saved items", "topics": "My topics", "friends": "Friends",
         "settings": "Settings", "quit": "Quit"}


def quoted(path):
    """Quote a path the way .desktop files expect."""
    for ch in '\\"`$':
        path = path.replace(ch, "\\" + ch)
    return '"' + path.replace("%", "%%").replace("\\", "\\\\") + '"'


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)
    print("added  ", path)


def main():
    ap = argparse.ArgumentParser(description="Add Desktop Buddy to the app menu.")
    ap.add_argument("--login", action="store_true", help="also start it when you log in")
    ap.add_argument("--remove", action="store_true", help="remove the menu icon and login start")
    opts = ap.parse_args()
    if opts.remove:
        for path in (MENU, LOGIN):
            if os.path.exists(path):
                os.remove(path)
                print("removed", path)
        return
    run = f"{quoted(sys.executable)} {quoted(os.path.join(HERE, 'buddy.py'))}"
    entry = ("[Desktop Entry]\nType=Application\nName=Desktop Buddy\n"
             f"Comment=A cartoon pet with news, facts and tiny breaks\nExec={run}\n"
             f"Icon={os.path.join(HERE, 'icon.png')}\nTerminal=false\n")
    menu = entry + ("Categories=Utility;\nKeywords=pet;news;break;\nStartupWMClass=desktop-buddy\n"
                    f"Actions={';'.join(PAGES)};\n")
    for page, name in PAGES.items():
        menu += f"\n[Desktop Action {page}]\nName={name}\nExec={run} --open {page}\n"
    write(MENU, menu)
    if opts.login:
        write(LOGIN, entry + "X-GNOME-Autostart-enabled=true\nX-GNOME-Autostart-Delay=15\n")


if __name__ == "__main__":
    main()
