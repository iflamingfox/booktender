# Booktender

A personal librarian for Claude. It learns why you read, then finds books for the mood or need you're in right now.

Most recommendations start from what you read last. Booktender starts from what you want a book to do for you today, and from a profile of your taste that you can read, correct and keep.

> **Early version.** All four skills work, but they have been tried by very few readers so far.

## What it does

**Get to know me.** Give it a Goodreads export, a pasted list, a photo of your shelves or a Kindle screenshot. It writes a portrait of you as a reader, down to why certain books lose you, then offers a short interview: skip it, pick from suggested answers, or answer in your own words. You do this once.

**Find my next book.** Say what you need, such as "something funny and kind about people who are good at their jobs". It comes back with five books you haven't read, and searches well past the bestsellers: book blogs, small presses, translation prizes, independent bookshops. Each pick says why it suits you, and where it might miss.

**Evaluate a list.** Share a "best of" list as a link, text or photo. Every book gets a verdict (You'll like this, Maybe, Probably not or Can't tell) and a reason tied to your profile. It looks each book up first, and sets aside the ones you already know. See [an example](examples/evaluated-list.md).

**Keep my list.** Tell it "save that one", "not interested" or "didn't like it" and it remembers. It asks why, once, and uses the answer. If you like, it makes you a private page with your picks, your list and your profile, where you can do all of that with buttons.

### An example pick

For the [invented reader](examples/reader-profile.md) in this repository, who asked for that:

> ### Making Things Work
> Nancy Hiller · Lost Art Press
>
> **What it is:** Short, true and often very funny stories from a cabinetmaker who mostly runs her shop alone: difficult clients, tight budgets and awkward installations.
>
> **Why it fits you:** You said you'd go anywhere with someone who is good at something and doesn't brag about it. She has decades of skill, and spends most of the book telling you what went wrong.
>
> **Lenses:** Good at their work · Small life, sharp eye
>
> **Risks:** These are separate essays, so nothing builds. Money worries run through them, and the humor can be bawdy.
>
> **Actions:** Save for later · Maybe later · Not today · Not interested · Already read
>
> Read about it: [Wood News](https://info.highlandwoodworking.com/woodworking_books/making-things-work-tales-from-a-cabinetmakers-life-book-review.html), [American Craft](https://craftcouncil.org/magazine/article/unvarnished-truth)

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
- The page is optional. It is a private Claude artifact that only you can open, unless you share it, and its data stays readable only by you. It holds a copy of your list and profile on Claude's servers.
- The plugin has no server, account or tracking of its own. Claude reads your files to do the work, so they are part of your conversation with Claude.
- Web searches are about books. The skills tell Claude to keep your name, profile and history out of them.
- Your private notes in a Goodreads export are not imported.
- Your profile changes only when you agree.

## What runs

Two small Python scripts, with no dependencies and no network access. [`import_library.py`](skills/get-to-know-me/scripts/import_library.py) reads a Goodreads export. [`shelf.py`](skills/keep-my-list/scripts/shelf.py) checks whether you already know a book, records what you decide and prepares the list for your page. The [page](skills/keep-my-list/assets/page.html) is one HTML file that loads two fonts from Google Fonts and nothing else.

To run the tests: `python3 -m unittest tests/test_scripts.py`
