#!/usr/bin/env python3
"""Check candidate books against a reader's shelves, and record what they decide.

  shelf.py check FOLDER "Title | Author" ["Title | Author" ...]
  shelf.py record FOLDER "Title | Author" ACTION [--why TEXT] [--need TEXT] [--rule-out book|author|similar]

ACTION is one of: save-for-later, maybe-later, not-today, reading, liked,
didnt-like, didnt-finish, not-interested, already-read.
"""
import argparse
import csv
import difflib
import json
import os
import re
import sys
import tempfile
import unicodedata
from datetime import datetime, timezone

ACTIONS = ["save-for-later", "maybe-later", "not-today", "reading", "liked",
           "didnt-like", "didnt-finish", "not-interested", "already-read"]


def plain(text):
    text = unicodedata.normalize("NFKD", text.casefold())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^\w]+", " ", text).strip()


def full_title(title):
    """Title without a series note such as '(Dune, #1)' or a leading article."""
    title = re.sub(r"\s*\([^)]*\)\s*$", "", title)
    return re.sub(r"^(the|a|an) ", "", plain(title))


def short_title(title):
    return full_title(re.split(r":| - ", title, maxsplit=1)[0])


def author_words(author):
    return {w for w in plain(author).split() if len(w) > 1}


def same_author(a, b):
    """Share a surname-like word; an unknown author matches anyone."""
    a, b = author_words(a), author_words(b)
    if not a or not b:
        return True
    return len(a & b) >= min(2, len(a), len(b))


def compare(title, author, other_title, other_author):
    if not same_author(author, other_author):
        return None
    if full_title(title) == full_title(other_title):
        return "match"
    if short_title(title) == short_title(other_title):
        # "Dune" and "Dune: A Novel" are one book; two different subtitles may not be.
        both = ":" in title and ":" in other_title
        return "possible" if both else "match"
    ratio = difflib.SequenceMatcher(None, full_title(title), full_title(other_title)).ratio()
    return "possible" if ratio >= 0.85 else None


def split(book):
    title, _, author = book.partition("|")
    if not title.strip():
        sys.exit(f"No title in {book!r}. Write it as 'Title | Author'.")
    return title.strip(), author.strip()


def load_list(folder):
    path = os.path.join(folder, "book-list.json")
    if not os.path.exists(path):
        return {"version": 1, "books": []}
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        data["books"]
        return data
    except (ValueError, KeyError, TypeError) as err:
        sys.exit(f"book-list.json is damaged ({err}). Nothing was changed. Fix or restore it first.")


def load_history(folder):
    path = os.path.join(folder, "reading-history.csv")
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def check(args):
    history, listed = load_history(args.folder), load_list(args.folder)["books"]
    if not history:
        print("Note: no reading-history.csv here, so only recorded decisions were checked.")
    for book in args.books:
        title, author = split(book)
        found = []
        for h in history:
            hit = compare(title, author, h["title"], h["author"])
            if hit:
                found.append((hit, h["status"], h["title"], h["author"]))
        for b in listed:
            hit = compare(title, author, b["title"], b["author"])
            if hit and b["status"] != "not-today":
                found.append((hit, b["status"], b["title"], b["author"]))
            elif author and b.get("rule_out") == "author" and b["status"] == "not-interested" \
                    and b["author"] and same_author(author, b["author"]):
                found.append(("match", "author ruled out", b["title"], b["author"]))
        exact = [f for f in found if f[0] == "match"]
        if exact:
            verdict = "KNOWN: " + "; ".join(sorted({f"{s} ({t} by {a})" for _, s, t, a in exact}))
        elif found:
            verdict = "CHECK: may be " + "; ".join(sorted({f"{t} by {a} ({s})" for _, s, t, a in found}))
        else:
            verdict = "NEW"
        print(f"{title} | {author} -> {verdict}")


def record(args):
    title, author = split(args.book)
    data = load_list(args.folder)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    entry = next((b for b in data["books"] if compare(title, author, b["title"], b["author"]) == "match"), None)
    if entry is None:
        entry = {"title": title, "author": author, "status": args.action, "events": []}
        data["books"].append(entry)
    event = {"at": now, "action": args.action}
    if args.why:
        event["why"] = args.why
    if args.need:
        event["need"] = args.need
    entry["events"].append(event)
    if args.action != "not-today":  # a passing mood must not undo an earlier decision
        entry["status"] = args.action
        entry.pop("rule_out", None)
        if args.action == "not-interested":
            entry["rule_out"] = args.rule_out
    entry["updated"] = now
    os.makedirs(args.folder, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=args.folder, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, os.path.join(args.folder, "book-list.json"))
    print(f"Recorded: {entry['title']} is {entry['status']}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(required=True)
    p = sub.add_parser("check")
    p.add_argument("folder")
    p.add_argument("books", nargs="+")
    p.set_defaults(run=check)
    p = sub.add_parser("record")
    p.add_argument("folder")
    p.add_argument("book")
    p.add_argument("action", choices=ACTIONS)
    p.add_argument("--why")
    p.add_argument("--need")
    p.add_argument("--rule-out", choices=["book", "author", "similar"], default="book")
    p.set_defaults(run=record)
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
