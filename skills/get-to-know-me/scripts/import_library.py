#!/usr/bin/env python3
"""Turn a Goodreads export into Booktender's reading history and an evidence summary.

Usage: import_library.py EXPORT.csv FOLDER

Writes FOLDER/reading-history.csv, merging with any history already there, and
prints a summary of the contrasts that say most about a reader's taste.
Private notes in the export are ignored on purpose.
"""
import csv
import os
import re
import sys
import tempfile
from collections import Counter, defaultdict

FIELDS = ["title", "author", "status", "rating", "date_read", "date_added",
          "pages", "year", "shelves", "review", "source"]
REQUIRED = {"Title", "Author", "Exclusive Shelf"}
ABANDONED = re.compile(r"dnf|did[- ]?not[- ]?finish|didn.?t[- ]?finish|abandon|gave[- ]?up|unfinished", re.I)


def read_goodreads(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = REQUIRED - set(reader.fieldnames or [])
        if missing:
            sys.exit(f"Not a Goodreads export: missing column(s) {', '.join(sorted(missing))}.")
        for row in reader:
            title = (row.get("Title") or "").strip()
            if not title:
                continue
            exclusive = (row.get("Exclusive Shelf") or "").strip()
            shelves = [s.strip() for s in (row.get("Bookshelves") or "").split(",") if s.strip()]
            if exclusive and exclusive not in shelves:
                shelves.insert(0, exclusive)
            if any(ABANDONED.search(s) for s in shelves):
                status = "did-not-finish"
            elif exclusive in ("read", "currently-reading", "to-read"):
                status = exclusive
            else:
                status = "other"
            rating = (row.get("My Rating") or "0").strip()
            review = re.sub(r"<[^>]+>", " ", row.get("My Review") or "")
            yield {
                "title": title,
                "author": re.sub(r"\s+", " ", (row.get("Author") or "").strip()),
                "status": status,
                "rating": rating if rating in ("1", "2", "3", "4", "5") else "",
                "date_read": (row.get("Date Read") or "").strip(),
                "date_added": (row.get("Date Added") or "").strip(),
                "pages": (row.get("Number of Pages") or "").strip(),
                "year": (row.get("Original Publication Year") or row.get("Year Published") or "").strip(),
                "shelves": ", ".join(shelves),
                "review": re.sub(r"\s+", " ", review).strip(),
                "source": "goodreads",
            }


def key(book):
    return (book["title"].casefold(), book["author"].casefold())


def merge(path, new_books):
    """New export wins for a book it contains; books from other sources stay."""
    books = {}
    if os.path.exists(path):
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                books[key(row)] = {k: row.get(k) or "" for k in FIELDS}
    before = len(books)
    for book in new_books:
        books[key(book)] = book
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path) or ".", suffix=".tmp")
    with os.fdopen(fd, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, FIELDS)
        writer.writeheader()
        writer.writerows(books.values())
    os.replace(tmp, path)
    return list(books.values()), before


def line(book, review=False):
    text = f"- {book['title']} ({book['author']})"
    if book["rating"]:
        text += f": {book['rating']}"
    if review and book["review"]:
        text += f' | review: "{book["review"][:400]}"'
    return text


def section(title, lines, limit=40):
    if not lines:
        return
    print(f"\n## {title}")
    print("\n".join(lines[:limit]))
    if len(lines) > limit:
        print(f"- ...and {len(lines) - limit} more in reading-history.csv")


def summarize(books):
    count = Counter(b["status"] for b in books)
    rated = [b for b in books if b["rating"]]
    spread = Counter(b["rating"] for b in rated)
    print(f"# Evidence from {len(books)} books")
    print("Status: " + ", ".join(f"{s} {n}" for s, n in count.most_common()))
    if not rated:
        print("Ratings: none. Rely on finished and abandoned books, reviews and the interview.")
    else:
        print("Ratings: " + ", ".join(f"{r} stars {spread.get(r, 0)}" for r in "54321"))
        top, share = spread.most_common(1)[0]
        if share / len(rated) >= 0.5 and len(rated) >= 10:
            print(f"Note: {share} of {len(rated)} rated books got {top} stars, so that rating says little. "
                  "Look hardest at the others.")
    if count["read"] < 20:
        print("Note: fewer than 20 finished books. Label the profile provisional.")

    low = sorted((b for b in rated if int(b["rating"]) <= 3), key=lambda b: b["rating"])
    section("Rated 3 or lower", [line(b, True) for b in low])
    section("Did not finish", [line(b, True) for b in books if b["status"] == "did-not-finish"])

    by_author = defaultdict(list)
    for b in rated:
        by_author[b["author"]].append(b)
    contrasts = []
    for author, group in sorted(by_author.items()):
        ratings = [int(b["rating"]) for b in group]
        if max(ratings) - min(ratings) >= 2:
            group.sort(key=lambda b: b["rating"], reverse=True)
            contrasts.append(f"- {author}: " + "; ".join(f"{b['title']} {b['rating']}" for b in group))
    section("Same author, different ratings", contrasts)

    section("Favorites with a review", [line(b, True) for b in rated if b["rating"] == "5" and b["review"]])
    section("Rated 5", [line(b) for b in rated if b["rating"] == "5"], limit=120)
    loyal = [(a, n) for a, n in Counter(b["author"] for b in books if b["status"] == "read").most_common() if n >= 3]
    section("Authors read three or more times", [f"- {a}: {n}" for a, n in loyal], limit=15)
    section("Started, not finished yet", [line(b) for b in books if b["status"] == "currently-reading"])
    section("Want to read (direction, not proof of taste)",
            [line(b) for b in books if b["status"] == "to-read"], limit=60)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    export, folder = sys.argv[1:]
    try:
        new = list(read_goodreads(export))
    except (OSError, UnicodeDecodeError, csv.Error) as err:
        sys.exit(f"Could not read {export}: {err}")
    if not new:
        sys.exit("The export has no books in it.")
    os.makedirs(folder, exist_ok=True)
    books, before = merge(os.path.join(folder, "reading-history.csv"), new)
    summarize(books)
    if before:
        print(f"\nMerged into an existing history of {before} books.")


if __name__ == "__main__":
    main()
