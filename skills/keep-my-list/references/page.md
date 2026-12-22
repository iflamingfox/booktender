# The reader's page

`assets/page.html` is the whole page. It holds no reader data: it shows what is in its own small database. Don't rewrite it or paste books into it. If the reader wants it to look different, change a copy and publish that.

You need tools that can publish an artifact and read and write its database. They have different names in different versions of Claude, so look for them by what they do. If you don't have them, or saving isn't available on the reader's plan, say so in one line and carry on in conversation. Nothing else in Booktender depends on the page.

## Who writes what

| Path | Holds | Written by |
| --- | --- | --- |
| `state/picks` | the latest five picks or evaluated list | you |
| `state/profile` | the profile, for reading | you |
| `shelf/1`, `shelf/2`... | the book list, up to 100 books in each | you |
| `taps/*` | one decision each, not yet collected | the page |
| `asks/*` | corrections to the profile, in the reader's words | the page |

Never write to `taps` or `asks`. Read them, then delete what you have dealt with.

## Make it

1. Tell the reader it is private to them and holds a copy of their list and profile on Claude's servers. Wait for a yes.
2. Check `SHELF page FOLDER`. If there is an address, update that page instead.
3. Publish `assets/page.html` as a new artifact called "My Booktender". Leave it private.
4. Declare its database, so that only the owner can read or write, even if the page is shared one day:

   `{"db": {"rules": [{"path": "", "read": "owner", "write": "owner"}]}}`
5. Run `SHELF page FOLDER URL` to remember the address.
6. Fill it as below, then give them the link.

## Fill it

Complete examples of picks and a profile are in `examples/page/` in the plugin.

**Picks or an evaluated list,** replacing `state/picks`:

```json
{
  "kind": "picks",
  "request": "Something funny and kind",
  "intro": "Start with Business as Usual. It has the letters you loved in 84, Charing Cross Road.",
  "made": "2026-12-22",
  "books": [
    {
      "title": "Business as Usual",
      "author": "Jane Oliver and Ann Stafford",
      "meta": "1933, reissued by Handheld Press",
      "about": "What it is",
      "fit": "Why it fits, or why it doesn't",
      "lenses": ["Good at their work"],
      "risks": "Where it might miss",
      "links": [{"label": "Stuck in a Book", "url": "https://..."}]
    }
  ]
}
```

For an evaluated list, set `kind` to `list`, `request` to the list's name, and give each book a `verdict`: `You'll like this`, `Maybe`, `Probably not`, `Can't tell` or `You already know`. Keep `request` under about 70 characters, because it is the page's headline. The words are the same as in the cards you showed in conversation.

**The book list:** run `SHELF export FOLDER OUTDIR` with a working folder of your own for OUTDIR, not the reader's folder. It writes `shelf-1.json` and so on. Put each file in the matching document, `shelf/1` and so on, replacing it whole. Delete any higher-numbered `shelf` document left over from before.

**The profile,** replacing `state/profile`, taken from `reader-profile.md` without rewording:

```json
{
  "updated": "2026-12-22",
  "headline": "One line from the portrait, under 70 characters",
  "portrait": ["First paragraph", "Second paragraph"],
  "lenses": [{"name": "Good at their work", "text": "...", "loved": ["Title"], "missed": ["Title"]}],
  "dials": [{"name": "Atmospheric weight", "setting": "Sad is welcome. Bleak is not.", "firm": "Firm"}],
  "moods": [{"name": "Comfort me", "lenses": "Good at their work"}],
  "words": ["Their own phrases"],
  "nos": ["Never suggest"]
}
```

Use plain text in every field. The page doesn't read Markdown.

## Collect taps

Do this before anything else, so that you never work from an old list.

1. Read every document in `taps`, and save them to a file as they came, with their ids.
2. Run `SHELF sync FOLDER THAT_FILE`. It adds each tap to the list once, keeps the latest decision when the page and the conversation disagree, and prints the ids that are safe to delete.
3. Export the list and update the `shelf` documents.
4. Only after that succeeds, delete the taps it named. In the other order, books would vanish from the page for a while.
5. Read `asks`. Take each one to the reader, and delete it once they have answered.
6. Tell the reader what you picked up, in one line: "I see you saved two and passed on one." Mention any place where a later decision won.

If the folder can't be reached, leave the taps where they are. They will keep.

## After a plugin update

If the reader's page behaves differently from this guide, publish the current `assets/page.html` to the same address. The database stays as it is.
