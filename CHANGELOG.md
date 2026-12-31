# Changelog

All notable changes are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [semantic versioning](https://semver.org/).

## [1.6.1] - 2026-12-31

A fix for scrolling, and editing inside a host app. The content format is unchanged. Existing files get the scrolling fix when they are next saved, or with `helix.py refresh`.

### Fixed
- **Scrolling that sticks:** in documents with tabs, Chrome and Edge could not scroll while the page was busy, even for a moment. The cause was the fixed background of the tab row, there since 1.4. The row looks the same and no longer holds up scrolling. The contents row on narrow screens had the same fault.

### Page and Blocks view
- **Changing view keeps your place:** the block you were working on, or else the first one in sight, is there in the other view.

### Inside a host app, such as a dashboard
- **No side panel in a frame:** the page takes the whole width. **Edit in Blocks** on a selected block opens it in Blocks view, with all its fields.
- `view {value, scroll: "frame"}` makes Blocks view scroll inside the frame as Page view does, so the frame keeps one height and nothing jumps when the view changes. Without `scroll` the host sizes the frame, as before.
- The editor now sends `view {value}` when the person changes the view inside the frame.
- Loading the saved revision of the open document keeps the tab, the place and the selected block.
- New suite `test_v161.py`.

## [1.6.0] - 2026-12-31

Making things. The editor now shows the finished page and lets you edit on it, charts are blocks instead of pictures, and presentations can use a second screen. Files without charts are the same as in 1.5 and still say `"spec": "1.5"`.

### Edit on the page
- **Page view** is the new way in on a computer: the finished page, exactly as it will be saved. Click any text and type. Tab moves to the next piece of text.
- The selected block has a **toolbar** (move, half width, colours, add a row, a card, a bar) and its fields in a **side panel**. With nothing selected, the panel holds the document's title, tabs, AI Notes and Revision Log.
- Drag a block by its dots, drag the end of a bar to change its value, click a box to tick it, drop pictures and files where you want them, and paste text or cells in place. Slides are shown as slides, one under the other.
- **Blocks view** shows the same document as before, as a list of forms. The choice is remembered. Phones open in Blocks view.
- Markdown with code, tables or other parts that would not survive being edited as formatted text is edited as text in the panel instead.
- New blocks start with example content to type over in Page view.

### Charts
- **Chart block:** columns, stacked columns, lines, an area or a donut, up to six series, with an optional target line, numbers on the chart and a note. It is drawn as HTML and SVG from its rows: no script and no picture. Pointing at a place shows its numbers.
- **Data button:** the page shows only the chart; Data opens the numbers under it (over it on a slide). Print shows the chart alone.
- In the editor the chart and its numbers sit side by side. Paste cells from Excel or Google Sheets, open a CSV file, swap rows and series, or turn a table into a chart and back. `$`, `%`, `K`, `M` and bracketed losses are understood.
- The series colours were checked for colour-blind readers on all three themes.

### Presenting
- **Present** in the editor shows the slides full screen, from the selected slide, with the file's own controls and Notes button.
- With a second screen connected, **Use second screen** puts the slides there and opens a window here with the notes, this slide, the next one and a timer. Chrome and Edge place both windows after asking once; elsewhere the notes open in a window of their own.

### For AI assistants
- **Smaller patches:** `replace_text`, `set_item`, `insert_item`, `delete_item` and `move_item` change a few words, one list item or one table row without sending the block again.
- **Shorter outline:** for a document of 60 blocks or more, `outline` lists sections instead of every block. For one 1,007-block document that is 14 KB instead of 221 KB. `--tab ID` opens one tab, `--full` everything. `get --section` reads a heading with everything under it.
- The guide has a section on charts, and tells assistants to use a Chart block instead of a picture of a chart.

### For readers and apps on older versions
- **Save a copy for Helix 1.4** (Options, or `helix.py older`) writes a separate copy with slides as headings and charts as tables, after listing what changes. The original is not touched.
- `spec` is now the lowest version that understands the content (`1.5`, or `1.6` with a chart), so older software is not warned about files it can read. 1.5.1 keeps a chart it does not know and says so.

### For apps that write or host Helix files
- New block type `chart` (`kind`, `rows`, and when used `values`, `target`, `note`); the stylesheet `CHART_CSS` follows `SLIDE_CSS` when a file has one. The page may now contain `<svg>` with `<path>` and `<circle>`, and `style` with `bottom`, `top`, `height` and `width` in percent (guide section 12).
- In a host's frame the editor stays in Blocks view. A `view` message switches to Page view, which fills the frame and sends no heights. `ready` now carries `spec` and `views`.
- New page [`docs/OS-BOUNDARY.md`](docs/OS-BOUNDARY.md): what the editor does and what a host does.
- `python tests/run_all.py --report results.md` writes a record of a test run. New suites `test_v16_page.py` and `test_v16_tool.py`, and the example `examples/charts/`.

## [1.5.1] - 2026-12-31

Fixes. The content format is unchanged: the data block still says `"spec": "1.5"`, and every file keeps its content, version and fingerprint. The page around the data is laid out differently, so files get these fixes when they are next saved, or with `helix.py refresh`.

### Fixed
- **Tabs and contents on iPhone and iPad:** they did nothing when a file was opened in the Files app, Mail or Messages, because that preview ignores links inside a page. Tabs are now switches, like the theme buttons, and need no links. On narrow screens the contents row is now chapters: All, or one part at a time, with a Next button at the end of each.
- **Present and Read view on phones** work in that preview too.
- **Pauses in long documents:** going to a section or changing tab made the browser check the whole document again. In a 23 MB, 1,007-block document on a slowed-down computer, a jump went from about 340 ms to 90 ms and a tab change from about 980 ms to 210 ms.
- **The Next button on slides** moved with the length of the slide title and the Notes button. The slide menu button now has a fixed width, long titles are cut short, and every control stays in its place.
- **Changing tab from far down a page** starts the new tab at its top.
- **Embedded in the Dashboard:** each click logged a harmless error in the browser console. It no longer does.

### Files from newer versions
- A block type this version does not know is now kept exactly as it is, in its place and with its files. Earlier versions dropped it without a word. The page shows a short note in its place, and the editor shows a card that can be moved, copied or deleted.
- The editor says when a file was made with a newer Helix, and asks before saving over it. `helix.py check` notes it, and `patch` refuses such a file unless `--force` is given.

### helix.py
- `refresh` gives older files the current page layout without changing their content, version, fingerprint or log.

### Known limit
- A web address ending in a section's id (`file.helix.html#s-...`) opens at that section only when it is in the first tab. Links inside the document to another tab still open it.

### For apps that write Helix files
`"spec"` stays `"1.5"` and the generator line says `1.5.1`. The page markup changed (guide section 12): tabs are `<input type="radio" class="tr">` with `<label for>` in the tab bar; contents also come as chapters (`<input type="radio" class="cr">`, `<nav class="chaps">`, `<div class="ch">`, `<p class="chnext">`); a link in the text to another tab is `<label class="xl" for>`; decks have a checkbox `hx-fl` with labels; `<html>` may carry `data-long`; an unknown block is `<section class="unk">`. An app that checks the page against a list of allowed elements needs `input` (radio and checkbox, with `type`, `class`, `name`, `id`, `checked`) and `label` (`for`, `class`) inside `<main>`. Keep blocks whose type you do not know. New test suite `tests/test_v151.py`.

## [1.5.0] - 2026-12-18

Presentations. A Helix file can now be a slide deck as well as a document: the same single file, still with no scripts, read as a long document or presented one 16:9 slide per screen. The data block says `"spec": "1.5"`; files without slides look exactly as before.

### Slides and the present view
- **Slide block:** starts a slide. It holds the layout, a small label above the title, the title, a subtitle, a footer line and speaker notes. The blocks after it, up to the next Slide block, are the slide's content, so every existing block works on a slide.
- **Seven layouts:** Content, Title, Section divider, Image beside text, Large image, Two columns and Big statement.
- **Present view:** one 16:9 slide per screen that scales with the window. Arrow keys, Space, Page Down, Home, End, the scroll wheel and swiping move one slide. Each slide has Previous and Next, a slide menu listing every slide, the slide number, a Read view link, the theme switch, a Notes button for the speaker notes and a full-screen hint (F11, or Control-Command-F on a Mac). Pictures enlarge on click as before. Text can be selected while presenting.
- **Read view:** the same file as a long document, with a Slides contents list and a Present button on each slide that starts presenting from it. A Present button in the tool row starts at slide 1.
- **Opens as a presentation** when `options.view` is `present`; otherwise as a document. Readers can switch either way.
- **Printing:** printed while presenting, a deck gives one 16:9 page per slide in the current theme, so Print, then Save as PDF, gives a PDF of the deck. A document printed from Read view prints as before.
- **Phones:** slides become stacked cards.
- **Tabs:** slides are numbered across tabs, and presenting shows every tab's slides in order. Content before a tab's first slide appears only in Read view.

### Blocks
- **Bar colours:** each bar in a bar comparison may have a tone (good, caution, bad or neutral). Without one it uses the accent as before.
- **Logo rows:** an Images block can be shown as a row of small logos with their names beside them.

### Editor
- **Slide** in the block picker (new Presentation category), with its layout, label, subtitle, footer line and speaker notes. Slide cards are numbered (Slide 1, Slide 2 and so on).
- **Make slides from the sections** (Options) turns a document into slides: a title slide from the document title, a slide for each titled section, headings as slide labels, short lines as subtitles and footer lines, and collapsibles as speaker notes. One Ctrl+Z undoes it.
- **When the file opens, show:** the document or the presentation (Options).
- **Presentation** starting point: a ready-made deck to fill in.
- A colour menu on each bar, and a "Show as a row of small logos" box on Images blocks.

### Format, helix.py and guides
- New block type `slide`; `options.view`; `tone` on bar items; `style: "logos"` on images blocks. All are written only when used, so older files keep their exact form and hash.
- The slide stylesheet (`SLIDE_CSS` in `helix.py`, written readably in `src/slides.css`) is added to a file only when it has slides.
- `helix.py` renders, reads, exports and checks slides exactly like the editor; the Markdown export gives each slide a heading, its subtitle, footer line and speaker notes.
- Guide: new *Presentations* part in section 5 (how to write a good deck, the layouts, an example), and the slide markup in section 12. New example `examples/presentation/` and test suite `tests/test_v15.py`.

### For apps that write Helix files
Write `"spec": "1.5"`. To accept 1.5 files, allow the `slide` block type, `view` in options, `tone` on bar items, `style` on images blocks, and in the page: the slide markup (guide section 12), `data-view` on `<html>`, `<kbd>` and theme `<label>`s inside slide controls, and the stylesheet `DOC_CSS + SLIDE_CSS` (then the optional tab rule and font) when a file has slides.

## [1.4.0] - 2026-11-30

Faster editing. Almost everything is in the editor; the one format change is that text blocks keep headings, quotes and inline code, so pasted formatting survives. The data block says `"spec": "1.4"`.

### Editor
- **Save in place:** Save writes back over the same file where the browser allows it (Chrome and Edge), instead of asking for a new file each version. Every save that changes something records the next version (1, 1.1, 1.2; tick *major* for 2), with its own Revision Log entry. A save with no changes records nothing. When the file name carries the old version (`Plan_v1.1.helix.html`), the editor renames it where the browser supports that.
- **Recent files:** Open lists the files opened or saved on this device for one-click reopening (Chrome and Edge). The Edit-button landing page lists them too.
- **Draft autosave:** changes are kept on the device a second after each edit, without touching the file or the version. Reopening the editor offers to restore them. Saving clears them.
- **Paste with formatting:** pasting into a text block keeps headings, bold, italics, lists, quotes, inline code and links from Word, Google Docs, web pages and AI chats, and drops their styling. Markdown text (an assistant's Copy button) is formatted on paste.
- **Paste as blocks:** pasting with nothing selected turns the content into blocks: a single top heading becomes the title, section headings become block titles (or group headings when there are two levels), tables become table blocks, `> [!warning]`-style quotes become callouts, task lists become checklists, and Obsidian `[[links]]` become plain text. Pasted images become an Images block. One Ctrl+Z undoes the whole paste.
- **Convert to blocks** on Markdown blocks does the same for Markdown already in the document.
- **Type / in an empty text block** to open the block picker; the chosen block takes its place.
- **Heading and Quote buttons** in the text toolbar.
- **Word count** beside the size gauge.
- **New starting points:** Quick note, Summary report, Research review and Playbook (tabbed), alongside the existing six.
- "Start a new version on the next save" is gone: every save is a new version.
- **Paste as blocks** also splits sections marked by a bold line on its own (`**Evidence**`), which many assistants use instead of headings, and Word headings written as styled paragraphs.
- **Embedded mode for the Green Helix Dashboard:** when a sandboxed parent frame sends the Dashboard's messages, the editor hides its own file controls, follows the Dashboard's theme, draws the preview inside the frame, reports its height, and hands saves to the Dashboard. The message protocol is the one the Dashboard already uses, so the Dashboard can load the stock editor instead of a modified copy. Tested in `tests/test_embed.py`.

### Fixed
- On narrow screens the sticky tab bar and contents shortcuts showed a solid band that did not match the page gradient behind them. They now show the same fixed gradient (on iPhone and iPad, a blurred tint).

### Format, helix.py and guides
- Text blocks keep `<h3>`, `<h4>`, `<blockquote>` and `<code>` (`<h1>`, `<h2>` become `<h3>`; `<h5>`, `<h6>` become `<h4>`). `helix.py` sanitises and exports them to Markdown exactly like the editor.
- Guide sections 7 and 10 describe the new tags, saving and pasting. New test suite `tests/test_v14.py`.

### For apps that write Helix files
Allow the four new tags in text-block HTML (guide section 7) and write `"spec": "1.4"`. Nothing else changes.

## [1.3.0] - 2026-11-30

A new look that matches the Green Helix OS Design Standard V1.1, three themes that readers can switch without scripts, and six new blocks. Files stay script-free; the data block says `"spec": "1.3"`. A 1.3 reader keeps the revision hash of every older file.

### Fixed
- **Title area:** the AI Notes and Revision Log buttons overlapped the key-fact pills when both were used, showed the browser's disclosure triangle on screen, and looked the same as the fact pills. The title area is now one block with fixed spacing, the buttons are real buttons with icons, and the fact pills are quiet labels. A test renders all 32 combinations of title-area settings, on a desktop and a phone, and fails on any overlap.
- **AI Notes panel:** opens over the page in a scrolling panel instead of pushing the whole document down. Only one of AI Notes and Revision Log is open at a time.

### Format and rendering
- **Design-standard stylesheet** (`src/doc.css`): Figtree type sizes, panels separated by tone and shadow instead of outlines, pill controls, the eight category colours for chips, callouts and verdicts.
- **Themes:** Green Helix (default), Dark and White. `options.theme` sets the one the file opens in; a switch in the file changes it with CSS alone. Print is always light. Automatic dark mode is gone.
- **Figtree embedded** (Latin subset, about 27 KB) after the data block, so AI readers of the JSON never pay for it. `options.font: "system"` makes a lightweight file without it. The security line gains `font-src data:`.
- **Contents beside the page:** on wide screens a sticky list (newer Chrome highlights the section being read); on narrow screens a row of shortcuts at the top. On by default for new documents. The 1.2 sticky section bar (`options.nav`) now shows the same contents.
- **Reading-progress bar** along the top (`options.progress: false` removes it), in browsers with scroll-linked animation.
- **Folder-style tabs** that stay at the top while reading.
- **Edit button** in each file (`options.edit: false` removes it): opens the online editor, which asks for the file to be dropped in.
- **New blocks:** `steps` (timeline), `flow` (boxes joined by arrows, optionally highlighting the outcome), `bars` (bar comparison scaled from the first number in each value), `compare` (side-by-side columns such as Do / Don't), `copy` (copy-ready text that selects itself in one click) and `quote`.
- **Cards** can be laid out as a grid (`grid`) and each card can carry an ID (`mark`, such as V-04) and a coloured edge (`tone`), for verdict cards.

### Editor
- **Block picker:** the Add row keeps Text, Heading, Images and Table, and **More blocks…** opens every block grouped by category (Text, Media, Data, Layout, Reference) with a search box. The + between blocks opens the same picker.
- **Theme switch** in the toolbar; the editor itself follows the document's theme and uses Figtree.
- Options: contents, progress bar, Edit button and lightweight file. The accent colour swatches are replaced by the themes.
- Dropping a `.helix.html` file onto the editor opens it (outside a Files block). Opening the editor from a file's Edit button shows a drop prompt.

### helix.py and guides
- Every command understands the new blocks and settings (`build`, `unpack`, `get --md`, `outline`, `patch`, `check`). `build` turns contents on by default.
- `check` accepts the security line of 1.0 to 1.2 files.
- Guide: a **Make it look finished** section that tells AI assistants to use stats, bars, steps, flow, cards, compare and copy blocks instead of plain Markdown; the new blocks, settings, markup and themes. The quickstart and workflow guide carry the same instruction.
- `examples/research-report/` uses the 1.3 blocks. New test suite `tests/test_v13.py`; the parity test now covers the new blocks.

### For apps that write Helix files
1. Copy the 1.3 stylesheet (`DOC_CSS`) and, unless the file is lightweight, `DOC_FONT` at the end of the `<style>`; use the 1.3 security line.
2. Write `<html lang="en" data-theme="THEME">`, the header, the tool row and the contents exactly as guide section 12 shows.
3. Write `theme`, `font`, `progress` and `edit` only when they differ from the default, after `nav`, in that order. Write a card's `mark` and `tone`, and a cards block's `grid`, only when used.
4. Confirm real exports with `helix.py check` and `helix.py hash`.

## [1.2.0] - 2026-11-21

Report-style presentation. Everything new is optional: a file that uses none of it is byte-for-byte what 1.1 wrote, with the same revision hash. The data block says `"spec": "1.2"`.

### Fixed
- **#2:** in the editor's preview, switching tabs (and following contents or section links) showed "This content is blocked". In-page links now stay inside the preview. Saved files were never affected.

### Format and rendering
- **Stat tiles** (`stats`): a big value, a label and a small note per tile.
- **Cards** (`cards`): one card per option, risk or recommendation, numbered for ranked lists or plain, with a Markdown body and coloured tags (`good`, `caution`, `bad`, `neutral`).
- **Sources** (`sources`): title, link, date accessed, group and note; grouped on the page. Links that are not web addresses are shown as plain text.
- **Status chips** in table cells: `[[Built|good]]`, `[[Planned]]`.
- **Danger** and **Success** callout tones.
- **Title area** (all optional): a small line above the title (`options.eyebrow`), key-fact pills under the subtitle (`options.facts`), and a large title (`options.titleSize: "large"`).
- **Sticky section bar** (`options.nav`, off by default): links to each top-level section that stay at the top while reading. The table of contents option is unchanged; use either or both. Not printed.
- A logo of 100 KB or less is also the browser-tab icon.

### Editor
- Stats, Cards and Sources in the Add row (it now wraps onto two lines), each with its own form: tiles, cards with tags and reordering, sources with a date picker.
- Options panel: sticky section bar, and a Title area group (line above the title, key facts, title size).
- **Export for AI (.zip) is removed.** The file itself is the AI format (1.1). `helix.py unpack` still writes `content.md` and the loose files for anyone who wants them; "Export all images and files" remains.

### helix.py and guides
- Every command understands the new blocks: `outline` previews them, `get --md` and `unpack` write them as Markdown, `patch` edits them.
- Guide: the new blocks, chips, tones and settings in sections 4, 5 and 12; the workflow guide points report writers at stats, cards and sources.
- `docs/hash-vectors.json` gains a fifth case covering the 1.2 additions.
- `examples/research-report/`: a report in the 1.2 style, built entirely from a spec.

### For apps that write Helix files
Nothing is required: 1.1 output remains valid, and its hash is unchanged. To use the 1.2 features:
1. Copy the 1.2 stylesheet (`DOC_CSS` in `tools/helix.py`); it adds the classes for the new blocks, chips, tones, title area and section bar.
2. Write new settings only when used, after `about` and in this order: `eyebrow`, `facts`, `titleSize` (`"large"` only), `nav` (`true` only).
3. Write new blocks with all of their fields: `stats` items `{value, label, note}`; `cards` with `numbered` and items `{title, body, tags: [{text, tone}]}`; `sources` items `{title, url, accessed, group, note}`.
4. Render them with the markup in guide section 12 (*How each block is rendered*), and add the tab icon only for a logo of 100 KB or less.
5. Reproduce all five entries in `docs/hash-vectors.json`, and confirm real exports with `helix.py hash` (`match` and `canonical`) and `helix.py check`.

### Compatibility
- 1.1 and 1.0 files open, check and save unchanged; the test suite includes a file made by the 1.1 tool.
- 1.1 software does not know the new blocks or settings and drops them if it re-saves a 1.2 file that uses them.

## [1.1.0] - 2026-11-21

AI-native documents: identity, revisions, AI Notes and work handoffs. The format stays version 1 (every 1.0 file is a valid 1.1 file); the data block now says `"spec": "1.1"`.

### Format
- **Document identity and revisions.** `id` (permanent), `rev` (`n`, the visible `label` such as `1.1`, a content `hash` and the `parent` hash), `created`, `modified` and an optional `source`.
- **AI Notes** (`ai`): `notes` (Markdown), `focus` and `protect` (block or tab ids), and an optional assignment `work` (task, stage, role, assignee, status, objective, instructions, targets, sources, deliverables, definition of done, review, base). Placed near the top of the data block so readers meet it first.
- **Revision Log** (`log`): who changed what and when, which blocks, the status they claim and the checks run. Each entry can also carry the reviser's handback (`task`, `questions`, `next`, `review`), so a returned file is its own report: one file passes between assistants with nothing beside it. Statuses separate claims (`submitted`, `validated`) from review and approval, which a patch or return can never record.
- The visible page shows **AI Notes** and **Revision Log** as collapsed buttons under the title, never printed. Documents without them look as before (apart from a Revision Log button once a version is recorded).
- The "About this file" note now tells AI assistants to read the AI Notes first, read only the focus unless asked for a full review, and how to record a revision.
- A file whose data changed without a new revision fails `check`.
- Files with a newer `version` are refused by the editor and cannot be patched (they can still be read).

### Editor
- AI Notes box under the title: notes, plus a Focus / Do-not-change tick for every section. Assignments from other apps are kept and shown.
- Revision Log box: the history, a note for the next save, a major-version option and *Start a new version on the next save*.
- Saving changed content records one revision per editing session and names the file `Title_v1.1.helix.html`. Saving unchanged content keeps the revision. When the version changes, the editor asks where to save rather than overwriting the previous version.

### helix.py
- New commands: `outline` and `get` (read only the data block, never attachments; `get --focus` returns just the focus with the base hash), `asset`, `patch` (set, insert, delete, move, ai, title, attach; conflict detection, protected sections, automatic version and log entry), `diff`, `check --json`, `return-check` (from a returned file alone, or from a separate return for assistants without code) and `hash` (stored versus computed revision hash, canonical form and its first differences, for testing other writers).
- `docs/hash-vectors.json`: canonical JSON strings and SHA-256 values that other implementations must reproduce. A stored hash that does not match the content always fails `check`.
- `unpack` keeps every id and the revision record; `build` of an unchanged unpacked spec gives an identical file, and a changed one becomes the next revision.
- Specs may give blocks friendly ids (`"budget"`) for AI Notes to point at; `build` maps them to real ids. `by` and `kind` record who created the document; `--now` makes builds reproducible.

### Guides and examples
- `HELIX-WORKFLOW.md` (a two-page customisable template for AI workflows) and `HELIX-QUICKSTART.md` (one screen).
- The guide gains section 3A (revising with AI Notes, focus and patches), 3B (the return envelope), a mapping for project and workflow data, and how other apps can write Helix files.
- `examples/project-handoff/`: a project built by one AI, revised by another and handed back.

### Compatibility
- 1.0 files open, check and save normally; the first save that changes content gives them an id and version 1.1. Pre-1.0 `.hlx.html` files still open.
- Software older than 1.1 does not know the new fields and drops them if it saves a 1.1 file.

## [1.0.0] - 2026-11-16

First public release.

### Changed in the move to 1.0
- The format now has its public name, **Helix**, and its own extension, **`.helix.html`**.
- The format's public version is **1**. The numbers used during development (5 to 9) were pre-release.
- The command-line tool is now `helix.py`, and the guide is `HELIX-guide.md`.
- Opening an old file in the editor and choosing *Download copy* suggests the new `.helix.html` name.

### Compatibility
- Files made before 1.0 (`.hlx.html`, `"format":"hlx"`) are still opened by the editor and read by `helix.py`, and saving one writes the current format. This is tested against three saved development-era files.

### Editor
- Tabs and blocks: heading, text (rich), Markdown, callout (note / important / warning), checklist, table, collapsible, images and files; blocks can sit side by side.
- Attach any files, stored byte for byte, with optional SHA-256 fingerprints and per-file notes. Photos in image blocks can be scaled down; attached files never are.
- Paste Markdown or a spreadsheet range and get a Markdown block or table. HTML pasted into text blocks is sanitised.
- Options: contents list, five accent colours, logo, status (Draft / For review / Final), footer (author, version, date), fingerprints, and the "About this file" note.
- Six starting points: blank, project tracker, meeting notes, client package, client delivery, AI hand-over.
- Export for AI (.zip) and Export all images and files (.zip); print or save as PDF with every tab included.
- Light and dark mode, phone layout with tap-sized controls, undo and redo.
- Warns before saving files over 25 MB and when an attachment no longer matches its fingerprint.
- Mobile: installable web app that works offline (published through GitHub Pages).
- Save in place where the browser allows it (File System Access API); download or the share sheet elsewhere.

### Format
- One self-contained HTML file; the only script is the JSON data block, which comes first in the file, before the stylesheet.
- A Content-Security-Policy line forbids scripts, network access, frames and forms.
- A visible "About this file" section explains the file to humans and machines; the same words are stored as `about` in the data block.
- Tabs work with CSS only (`:target`), so they need no script.

### Tool and guide
- `helix.py`: `build` (from a JSON spec), `unpack` (content.md, spec.json, SHA256SUMS.txt, files/, images/), `check` and `md`. Standard library only. Its output is byte-identical to the editor's.
- `HELIX-guide.md`: instructions for AI assistants to make, read and check documents, with `helix.py` included so no other file is needed.

### Quality
- Automated tests cover the editor, the Python tool against the editor (including a randomised comparison of 700 specs), the Markdown converter against the editor (19,726 generated cases, no differences), fingerprints and integrity warnings, exports, templates, the guide followed literally, naming and old-file compatibility.

### Development history (pre-release)
The editor was built and tested over six checkpoints (internal versions 1 to 10). Two things worth knowing: a built-in viewer script was added and later removed, so that finished documents contain no script at all; and a client-copy variant planned for checkpoint 4 was not built.
