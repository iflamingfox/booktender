# Booktender

A personal librarian for Claude. It learns why you read, then finds books for the mood or need you're in right now.

Most recommendations start from what you read last. Booktender starts from what you want a book to do for you today, and from a profile of your taste that you can read, correct and keep.

> **Early version.** Three skills work today: getting to know you, finding your next book, and judging someone else's list. Managing your book list and a visual page come next.

## What it does

**Get to know me.** Give it a Goodreads export, a pasted list, a photo of your shelves or a Kindle screenshot. It drafts a profile of why you read, then offers a short interview: skip it, pick from suggested answers, or answer in your own words. You do this once.

**Find my next book.** Say what you need, such as "something funny and kind about people who are good at their jobs". It comes back with five books you haven't read, and searches well past the bestsellers: book blogs, small presses, translation prizes, independent bookshops. Each pick says why it suits you, and where it might miss.

**Evaluate a list.** Share a "best of" list as a link, text or photo. Every book gets a verdict (You'll like this, Maybe, Probably not or Can't tell) and a reason tied to your profile. It looks each book up first, and sets aside the ones you already know. See [an example](examples/evaluated-list.md).

Tell it "save that one", "not interested" or "didn't like it" and it remembers.

### An example pick

For the [invented reader](examples/reader-profile.md) in this repository, who asked for that:

> **Making Things Work** by Nancy Hiller
> Short, wry, true stories from a cabinetmaker who mostly runs her shop alone: difficult clients, tight budgets, awkward installations.
> **Why you, why now:** This is "good at their work" at its purest, and she is funny about it without bragging.
> **If you loved:** *All Creatures Great and Small*. Both are episodes from a working life, told against the teller.
> **Might miss if:** you want a story that builds. These are separate essays, and some of them are about money worries.
> [Wood News](https://info.highlandwoodworking.com/woodworking_books/making-things-work-tales-from-a-cabinetmakers-life-book-review.html), [American Craft](https://craftcouncil.org/magazine/article/unvarnished-truth)

## Install

**In the Claude app:** open Customize, then Plugins, then Add. Choose **Add marketplace** and enter `iflamingfox/booktender`, then install Booktender.

**In Claude Code:**

```
/plugin marketplace add iflamingfox/booktender
/plugin install booktender@booktender
```

Then say: "Get to know me as a reader." To use Goodreads, first export your library on the Goodreads website, under My Books, then Import and export.

Booktender works best with web search turned on and a folder on your computer connected.

## Your data

- Your profile, reading history and book list are ordinary files in a folder you choose: `reader-profile.md`, `reading-history.csv` and `book-list.json`. Open, edit or delete them whenever you like.
- The plugin has no server, account or tracking. Claude reads your files to do the work, so they are part of your conversation with Claude.
- Web searches are about books. The skills tell Claude to keep your name, profile and history out of them.
- Your private notes in a Goodreads export are not imported.
- Your profile changes only when you agree.

## What runs

Two small Python scripts, with no dependencies and no network access. [`import_library.py`](skills/get-to-know-me/scripts/import_library.py) reads a Goodreads export. [`shelf.py`](skills/find-my-next-book/scripts/shelf.py) checks whether you already know a book and records what you decide.

To run the tests: `python3 -m unittest tests/test_scripts.py`
