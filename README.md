# Green Helix Document Editor

Make one file that holds a whole deliverable: written sections, tables, checklists, photos and any number of attached files (PDFs, Word, Excel and so on). Send it to anyone. It opens in an ordinary browser on a phone or a computer, needs nothing installed, runs no scripts and never connects to the internet.

These files are called **Helix documents** and end in `.helix.html`. The editor that makes them is a single HTML file you can keep, run offline, or install on a phone.

**Version 1.6.** Open source: code under Apache-2.0, written material under CC BY 4.0 (see [NOTICE.md](NOTICE.md)).

## Try it

| I want to... | Do this |
|---|---|
| Use it on a phone or tablet | Open **<https://greenhelixsystems.github.io/green-helix-document-app/>** and choose *Add to Home Screen* (it then works offline). Notes in [mobile/README.md](mobile/README.md). |
| Use it on a computer | Download [`editor/green-helix-document-editor.html`](editor/green-helix-document-editor.html) and open it in Chrome, Edge, Safari or Firefox. |
| Have an AI assistant make a document for me | Give the assistant [`guide/HELIX-guide.md`](guide/HELIX-guide.md), [`tools/helix.py`](tools/helix.py) and your files. |
| Pass a document between AI assistants without wasting their context | Put [`guide/HELIX-QUICKSTART.md`](guide/HELIX-QUICKSTART.md) (one screen) or [`guide/HELIX-WORKFLOW.md`](guide/HELIX-WORKFLOW.md) (two pages, customisable) in each assistant's instructions, and give them `helix.py`. See [the example](examples/project-handoff/). |
| Check, unpack, build or patch documents from a script | Use [`tools/helix.py`](tools/helix.py) (Python 3.8+, no packages needed). |

Nothing you type or attach leaves your device. There is no server, no account and no tracking.

## What is in a Helix document

- **Tabs and blocks.** Headings, rich text, Markdown, callouts, checklists, tables, charts, collapsible sections, image galleries, file lists, stat tiles, cards, timelines, flows, bar comparisons, compare columns, copy-ready text, quotes, sources and slides.
- **Attached files, byte for byte.** Files are embedded exactly as they were. Each can carry a SHA-256 fingerprint so the reader can confirm it has not changed.
- **Looks right everywhere** (redesigned in 1.3). Three themes readers can switch in the file (Green Helix, Dark and White) with no scripts, the Figtree typeface embedded, contents beside the page on a computer and as shortcuts on a phone, a reading-progress bar, a print layout that includes every tab, an optional logo, status label (Draft, For review, Final) and footer.
- **Starting points.** Blank, quick note, summary report, presentation, research review, playbook, project tracker, meeting notes, client package, client delivery and AI hand-over.
- **Readable by people and machines.** The complete content is also stored as JSON at the very start of the file, with a visible "About this file" note explaining it. `helix.py unpack` produces plain `content.md` plus the original files when loose files are wanted, but an AI does not need them.
- **AI Notes and a Revision Log** (new in 1.1). Two small buttons under the title. *AI Notes* hold instructions for AI assistants, the sections to focus on, the sections to leave alone and an optional assignment. *Revision Log* shows every version: who changed what, and when. Both are visible to readers, collapsed by default and never printed.
- **Report-style blocks** (new in 1.2). Stat tiles, numbered option cards with coloured tags, status chips in tables, Danger and Success callouts, and a sources block that records when each source was read. An optional title area (a small line above the title, key-fact pills, a large title) and contents beside the page make long reports easy to read. See [the example report](examples/research-report/).
- **More ways to show things** (new in 1.3). Timelines, process flows, bar comparisons, Do / Don't columns, copy-ready text and quotes, plus verdict cards with an ID and a coloured edge. In the editor, the common blocks sit on the Add row and the rest are one click away in a searchable picker.
- **Edit on the page** (new in 1.6). The editor shows the finished page: click any text and type, drag a block or the end of a bar, tick a box, drop a picture where you want it. The selected block has a toolbar, and its fields sit at the side. *Blocks* view is one click away.
- **Charts** (new in 1.6). Columns, stacked columns, lines, an area or a donut, drawn from the numbers with no scripts and no picture. Paste cells from a spreadsheet to fill one. Readers press **Data** to see the numbers. See [the example](examples/charts/).
- **Presentations** (new in 1.5). Add Slide blocks and the same file becomes a slide deck: one 16:9 slide per screen that scales with the window, arrow keys to move, a slide menu, speaker notes, the theme switch and zoomable pictures, all with no scripts. Switch to Read view for the long document, and print while presenting for one slide per page. In the editor, *Make slides from the sections* turns an existing document into slides. Bars can be coloured, and images can be shown as a row of logos. Since 1.6 the editor has a **Present** button; with a second screen connected it puts the slides there and the speaker notes, next slide and timer in front of you. See [the example deck](examples/presentation/).
- **Versions that travel with the file** (new in 1.1). Each document has a permanent id and a version number. Saving changes makes the next version, named `Report_v1.1.helix.html`. Ids of tabs, blocks and files never change, so an assistant can change one section and leave everything else byte for byte.
- **Easy to reopen and quick to edit** (faster in 1.4). Open the file in the editor (or press its Edit button and drop it in) and everything is editable again. Save writes back over the same file and records the next version; recent files reopen in one click; unsaved changes are kept on your device. Paste from Word, Google Docs, web pages or an AI chat and the formatting is kept, or paste with nothing selected to turn the content into finished blocks.

## The format in a minute

A Helix document is an ordinary HTML file with three rules:

1. **No scripts.** The only `<script>` tag holds the JSON data. A strict Content-Security-Policy line in the file forbids everything else, so a viewer cannot be made to run code from it.
2. **Nothing outside the file.** Images and attachments are embedded as `data:` links. Nothing is fetched.
3. **Everything visible.** There is no hidden text. What a program can read from the file, a person can see.

Because it is plain HTML, any browser can open it, and `helix.py check` can confirm that a file follows the rules and that the visible page matches its data. See [docs/FORMAT.md](docs/FORMAT.md) for the plain-language description.

## Working with AI assistants

Version 1.1 is designed so an assistant reads only what its task needs:

```
python tools/helix.py outline Report_v1.helix.html        # id, version, AI Notes, a one-line outline (reads no attachments)
python tools/helix.py get Report_v1.helix.html --focus    # just the sections the AI Notes point to
python tools/helix.py patch Report_v1.helix.html patch.json   # change blocks by id -> Report_v1.1.helix.html
python tools/helix.py diff Report_v1.helix.html Report_v1.1.helix.html
python tools/helix.py refresh Report_v1.helix.html          # an older file gets the current page layout; content and version unchanged
python tools/helix.py return-check --doc Report_v1.1.helix.html --base Report_v1.helix.html   # reads the report inside the file
```

One file goes back and forth: the reviser's report (summary, questions, next step, needs review) is saved in the file's Revision Log. Apps that write Helix files themselves can test their revision hash with `helix.py hash` and [`docs/hash-vectors.json`](docs/hash-vectors.json). A patch names the revision it was made from, so a stale edit is refused instead of overwriting newer work. Protected sections cannot be changed, and an assistant cannot mark its own work as reviewed or approved. Section 3A of the guide has the details.

## Repository map

```
editor/    the desktop editor: one HTML file (generated from src/)
mobile/    the same editor packaged as an installable web app; published to GitHub Pages
tools/     helix.py, the build / unpack / check tool (one Python file, standard library only)
guide/     HELIX-guide.md (full instructions, with helix.py included), HELIX-WORKFLOW.md and HELIX-QUICKSTART.md
examples/  a worked project handoff between two AI assistants, a report in the Helix report style, a presentation, and charts
docs/      FORMAT.md, the format in plain language; OS-BOUNDARY.md, for apps that host the editor or store Helix files
src/       the source everything above is built from
build/     build.py, which regenerates the generated folders from src/
tests/     automated tests (python tests/run_all.py)
```

Do not edit `editor/`, `mobile/`, `tools/helix.py` or anything in `guide/` by hand; change `src/` and run `python build/build.py`.

## Known limits

- **A modern browser is needed** to open the editor (current Chrome, Edge, Safari or Firefox). Finished documents open in any browser that shows web pages.
- **No viewer or script runs inside a document**, by design. That means no search box, no live filtering and no formulas inside a finished file.
- **25 MB per file.** Embedding makes attachments about one third bigger, so plan for about 18 MB of originals. The editor warns before saving anything larger.
- **Some email systems block `.html` attachments** (or `.html` files they cannot scan). If that happens, send a link, put the file in a zip, or share it through a file service.
- **The second screen** while presenting is set up for you in Chrome and Edge, after you allow it once. In Safari and Firefox the notes open in their own window, and you move the slides to the other screen yourself.
- **Saving in place** (overwriting the same file) needs a browser that supports it, such as Chrome or Edge on a computer. Elsewhere the editor saves a copy to your downloads or the share sheet.
- **Documents carry their attachments to everyone who receives them.** Include only what the recipient should have.

Found a problem? Please open an issue (see [CONTRIBUTING.md](CONTRIBUTING.md)).

## Building and testing

```
python build/build.py       # regenerate editor/, mobile/, tools/helix.py and guide/
python build/build.py --check   # fail if the committed files are out of date
python tests/run_all.py     # run every test suite (add --report results.md for a record of the run)
```

Building needs Python 3.8+, Pillow and Node.js. The tests also need Playwright with Chromium. Details in [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

Code: [Apache License 2.0](LICENSE). Written material (docs, the guide's text, this README): [CC BY 4.0](LICENSE-docs.md). The **Green Helix** name and logo are not licensed; forks must replace them ([NOTICE.md](NOTICE.md)).

Copyright 2026 Green Helix Systems.
