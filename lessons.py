"""The learning path: one short lesson a day, then a question about its topic on a later day."""
import json
import os
import random


def tidy_questions(saved):
    """{topic: [(question, right answer, [wrong answers], why)]}, without anything unusable."""
    out = {}
    for topic, items in saved.items() if isinstance(saved, dict) else ():
        for i in items if isinstance(items, list) else ():
            if isinstance(i, dict) and i.get("q") and i.get("right") and isinstance(i.get("wrong"), list) and i["wrong"]:
                out.setdefault(str(topic), []).append(
                    (str(i["q"]), str(i["right"]), [str(w) for w in i["wrong"][:3]], str(i.get("why") or "")))
    return out


def load(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


class Lessons:
    """How far you are with each topic, and what's next. Days are dates like "2026-01-31"."""

    def __init__(self, path=None, questions=None):
        self.path = path
        self.questions = tidy_questions(load(questions)) if questions else {}
        self.topics, self.shown, self.asked, self.ready = {}, "", "", None
        saved = load(path) if path else {}
        try:
            self.topics = {str(name): {k: int(t.get(k, 0)) for k in ("read", "asked", "right")} for name, t in saved["topics"].items()}
            self.shown, self.asked = str(saved["shown"]), str(saved["asked"])      # the last days with a lesson and a question
            if saved["ready"]:
                self.ready = str(saved["ready"][0]), str(saved["ready"][1])        # what to ask about, and when it was read
        except (KeyError, TypeError, ValueError, AttributeError, IndexError):
            pass

    def of(self, name):
        return self.topics.setdefault(name, {"read": 0, "asked": 0, "right": 0})

    def question_due(self, day):
        """The topic to ask about today, if any: read on an earlier day, and not asked about yet."""
        if self.ready and self.ready[1] < day and self.asked != day and self.questions.get(self.ready[0]):
            return self.ready[0]
        return None

    def next_topic(self, names):
        """The topic with the fewest lessons so far. Ties go in the order of the list."""
        return min(names, key=lambda n: self.topics.get(n, {"read": 0})["read"], default=None)

    def practice(self, names):
        """A topic for an extra question: one you've read about, if possible."""
        names = [n for n in names if self.questions.get(n)]
        known = [n for n in names if self.topics.get(n, {"read": 0})["read"]]
        return random.choice(known or names) if names else None

    def read(self, name, day):
        self.of(name)["read"] += 1
        self.ready = name, day
        self.save()

    def answered(self, name, right, due=True):
        """Count an answer. If it was the question that was due, that's done now."""
        self.of(name)["asked"] += 1
        self.of(name)["right"] += bool(right)
        if due:
            self.ready = None
        self.save()

    def note(self, name):
        """One line on how a topic is going."""
        t = self.topics.get(name)
        if not t or not (t["read"] or t["asked"]):
            return "Not started"
        lessons = f"{t['read']} lesson" + ("" if t["read"] == 1 else "s")
        return lessons + (f" · {t['right']} of {t['asked']} right" if t["asked"] else "")

    def save(self):
        if not self.path:
            return
        try:
            with open(self.path + ".tmp", "w") as f:
                json.dump({"topics": self.topics, "shown": self.shown, "asked": self.asked, "ready": self.ready}, f, indent=2)
            os.replace(self.path + ".tmp", self.path)
        except OSError as e:
            print("couldn't save lessons:", e)
