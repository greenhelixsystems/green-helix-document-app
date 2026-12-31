# What the editor does, and what a host app does

*For anyone putting the Helix editor or format inside another app, such as a dashboard.*

The Green Helix Document Editor and `helix.py` are complete on their own. They work offline, need no account and send nothing anywhere. A host app may load the editor in a frame or call `helix.py`; it does not need to change either.

| | The editor and `helix.py` | The host app |
|---|---|---|
| The file | Defines the format, writes it, reads it, checks it | Stores the file as it is, byte for byte |
| Content | Every block, slide and chart, and how each looks | Nothing inside `<main>` or the data block |
| Versions | The revision number, fingerprint (`rev.hash`) and Revision Log | Which version is current, who may replace it |
| People | Records the name given for a revision | Accounts, sign-in, roles, permissions |
| Review | Refuses to let an AI record `reviewed` or `approved` | Recording a review or an approval |
| Sending | Saves to the device, or hands the file to the host by message | Upload, download links, sharing, email |
| Limits | Warns at 25 MB | Its own size, count and storage limits |
| Search and links | Ids for documents, tabs and blocks that do not change | An index, links between documents |

## Rules for a host

1. **Keep the file unchanged.** If the host rewrites a file, it must compute `rev.hash` itself (see `helix.py hash` and `docs/hash-vectors.json`).
2. **Read `spec` before editing.** It is the lowest version that understands the content: `1.5`, or `1.6` when the file has a chart. A host that only knows an earlier level can still show the file as a web page.
3. **Keep what you do not know.** Write unknown block types back exactly as they are, with the files they use.
4. **Never run anything from a file.** A Helix file has no scripts. Show it in a sandboxed frame without `allow-scripts`, and refuse a file that has a second `<script>`.
5. **Attachments are data.** Check them against their SHA-256 before use.

## The editor in a frame

The host loads the released editor in a sandboxed frame (`allow-scripts`, not `allow-same-origin`) and talks to it with `postMessage`. Nothing changes until the first message arrives.

| To the editor (`bridge: "green-helix-dashboard"`, `channel`) | |
|---|---|
| `theme {theme}` | `green`, `dark` or `light` |
| `load {bundle: {document, media}, preview}` | The data block and the attachments as base64, by id. Loading a new revision of the open document keeps the tab and the place (1.6.1) |
| `preview {value}` | Show or leave the finished page |
| `view {value, scroll}` | `page` or `blocks` (1.6). Page view fills the frame and scrolls inside it, so give the frame a fixed height. With `scroll: "frame"` (1.6.1) Blocks view does the same, so one height serves both |
| `save`, `saved {revision, log, modified}`, `save-error` | Ask for the file; confirm or reject it |
| `render {bundle, requestId}` | The finished file for a bundle, without opening it |

| From the editor (`bridge: "green-helix-editor"`) | |
|---|---|
| `ready {spec, views}` | It is loaded. `spec` and `views` are new in 1.6 |
| `loaded`, `modified {dirty}`, `error {message}` | |
| `height {height}` | The height of the content in the preview, and in Blocks view unless it scrolls in the frame |
| `view {value}` | The person changed the view inside the frame, with **Edit in Blocks** (1.6.1). Not sent for a change the host asked for |
| `save {html, note, major}`, `rendered {html, requestId}` | A finished file |

In a frame the editor leaves out Open, New, Save, Recent, Present, printing and draft saving: those belong to the host. It also leaves out the side panel: Page view takes the whole width, and Blocks view has every field.
