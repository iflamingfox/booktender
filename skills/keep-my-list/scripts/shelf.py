#!/usr/bin/env python3
"""Check books against a reader's shelves, record what they decide, and keep their page in step.

  shelf.py check FOLDER "Title | Author" ["Title | Author" ...]
  shelf.py record FOLDER "Title | Author" ACTION [--why TEXT] [--need TEXT] [--note TEXT]
                  [--rule-out book|author|similar] [--about TEXT] [--fit TEXT] [--lenses "One; Two"]
  shelf.py list FOLDER [ACTION]
  shelf.py sync FOLDER TAPS.json       apply taps read from the page's "taps" collection
  shelf.py export FOLDER OUTDIR        write shelf-1.json, shelf-2.json ... for the page
  shelf.py page FOLDER [URL]           show or remember the address of the reader's page

ACTION is one of: save-for-later, maybe-later, not-today, reading, liked,
didnt-like, didnt-finish, not-interested, already-read, note.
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
           "didnt-like", "didnt-finish", "not-interested", "already-read", "note"]
PASSING = {"not-today", "note"}  # these never change where a book stands
RULE_OUT = ["book", "author", "similar"]
DETAILS = ["about", "fit", "lenses"]
PER_FILE = 100  # books in each page file, well under the page's size limit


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
            if hit and b["status"] not in PASSING:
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


def when(text):
    try:
        at = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except ValueError:
        return datetime.fromtimestamp(0, timezone.utc)
    return at if at.tzinfo else at.replace(tzinfo=timezone.utc)


def add_event(data, title, author, event, details):
    """Add one decision. The latest decision sets the status, whatever order they arrive in."""
    entry = next((b for b in data["books"] if compare(title, author, b["title"], b["author"]) == "match"), None)
    if entry is None:
        entry = {"title": title, "author": author, "status": event["action"], "events": []}
        data["books"].append(entry)
    if event.get("tap") and any(e.get("tap") == event["tap"] for e in entry["events"]):
        return entry, False
    entry["events"] = sorted(entry["events"] + [event], key=lambda e: when(e["at"]))
    for key in DETAILS:
        if details.get(key):
            entry[key] = details[key]
    decisions = [e for e in entry["events"] if e["action"] not in PASSING]
    if decisions:
        last = decisions[-1]
        entry["status"] = last["action"]
        old = entry.pop("rule_out", "book")
        if last["action"] == "not-interested":
            entry["rule_out"] = last.get("rule_out", old)
    entry["updated"] = entry["events"][-1]["at"]
    return entry, True


def write_json(path, data):
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=folder, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, path)


def save_list(folder, data):
    write_json(os.path.join(folder, "book-list.json"), data)


def record(args):
    title, author = split(args.book)
    if args.action == "note" and not args.note:
        sys.exit("Give the note with --note.")
    data = load_list(args.folder)
    event = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "action": args.action}
    for key in ("why", "need", "note"):
        if getattr(args, key):
            event[key] = getattr(args, key)
    if args.action == "not-interested":
        event["rule_out"] = args.rule_out
    details = {"about": args.about, "fit": args.fit,
               "lenses": [x.strip() for x in (args.lenses or "").split(";") if x.strip()]}
    entry, _ = add_event(data, title, author, event, details)
    save_list(args.folder, data)
    print(f"Recorded: {entry['title']} is {entry['status']}.")


def show(args):
    books = load_list(args.folder)["books"]
    if args.action:
        books = [b for b in books if b["status"] == args.action]
    for b in sorted(books, key=lambda b: when(b.get("updated", "")), reverse=True):
        words = [e[k] for e in b["events"] for k in ("need", "why", "note") if e.get(k)]
        print(f"{b['title']} | {b['author']} -> {b['status']}" + (f" ({'; '.join(words)})" if words else ""))
    print(f"{len(books)} books")


def read_taps(path):
    """Accept a JSON array, an object holding one, or one JSON object per line."""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    try:
        rows = json.loads(text)
        if isinstance(rows, dict):
            rows = next((v for v in rows.values() if isinstance(v, list)), [rows])
    except ValueError:
        rows = []
        for line in text.splitlines():
            if line.strip().startswith("{"):
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    sys.exit(f"Can't read this tap, so nothing was changed: {line[:80]}")
    taps = []
    for row in rows:
        body = row.get("data", row)
        if isinstance(body, dict) and body.get("title") and body.get("action"):
            taps.append((str(row.get("id") or body.get("id") or ""), body))
    return sorted(taps, key=lambda t: when(t[1].get("at", "")))


def sync(args):
    data, done = load_list(args.folder), []
    for tap_id, tap in read_taps(args.taps):
        if tap["action"] not in ACTIONS:
            print(f"Skipped {tap['title']}: unknown action {tap['action']!r}.")
            continue
        event = {"at": str(tap.get("at", "")), "action": tap["action"], "from": "page"}
        if tap_id:
            event["tap"] = tap_id
        for key in ("why", "need", "note"):
            if tap.get(key):
                event[key] = str(tap[key])
        if tap["action"] == "not-interested":
            event["rule_out"] = tap.get("rule_out") if tap.get("rule_out") in RULE_OUT else "book"
        entry, new = add_event(data, str(tap["title"]), str(tap.get("author", "")), event, tap)
        extra = f" (why: {event['why']})" if event.get("why") else ""
        if tap["action"] not in PASSING and entry["status"] != tap["action"]:
            extra += f". A later decision stands: {entry['status']}"
        print(f"{'Added' if new else 'Already had'}: {entry['title']} -> {tap['action']}{extra}")
        done.append(tap_id)
    if done:
        save_list(args.folder, data)
    print("Safe to delete from the page: " + (" ".join(filter(None, done)) or "nothing"))


def export(args):
    books = []
    for b in load_list(args.folder)["books"]:
        if b["status"] == "not-today":
            continue
        latest = {k: next((e[k] for e in reversed(b["events"]) if e.get(k)), "") for k in ("why", "need")}
        notes = [e["note"] for e in b["events"] if e.get("note")]
        books.append({"title": b["title"], "author": b["author"], "status": b["status"],
                      "updated": b.get("updated", ""), **latest, "notes": notes,
                      **{k: b[k] for k in DETAILS if b.get(k)}})
    books.sort(key=lambda b: when(b["updated"]), reverse=True)
    chunks = [books[i:i + PER_FILE] for i in range(0, len(books), PER_FILE)] or [[]]
    for n, chunk in enumerate(chunks, 1):
        path = os.path.join(args.outdir, f"shelf-{n}.json")
        write_json(path, {"books": chunk})
        print(f"shelf/{n} <- {path} ({len(chunk)} books)")


def page(args):
    data = load_list(args.folder)
    if args.url:
        data["page"] = args.url
        save_list(args.folder, data)
    print(data.get("page") or "No page yet.")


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
    p.add_argument("--note")
    p.add_argument("--rule-out", choices=RULE_OUT, default="book")
    p.add_argument("--about")
    p.add_argument("--fit")
    p.add_argument("--lenses")
    p.set_defaults(run=record)
    p = sub.add_parser("list")
    p.add_argument("folder")
    p.add_argument("action", nargs="?", choices=ACTIONS)
    p.set_defaults(run=show)
    p = sub.add_parser("sync")
    p.add_argument("folder")
    p.add_argument("taps")
    p.set_defaults(run=sync)
    p = sub.add_parser("export")
    p.add_argument("folder")
    p.add_argument("outdir")
    p.set_defaults(run=export)
    p = sub.add_parser("page")
    p.add_argument("folder")
    p.add_argument("url", nargs="?")
    p.set_defaults(run=page)
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
