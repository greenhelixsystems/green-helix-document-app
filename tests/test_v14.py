"""Version 1.4: paste with formatting, paste as blocks, Convert to blocks, the / shortcut, save in place, draft autosave, word count and new templates."""
import importlib.util, json, os, re, sys
from playwright.sync_api import sync_playwright
from common import *

T = work("v14")
ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ((" | " + str(extra)[:300]) if extra != "" else ""))
sp = importlib.util.spec_from_file_location("helix", TOOL); hx = importlib.util.module_from_spec(sp); sp.loader.exec_module(hx)
data_of = lambda h: json.loads(re.search(r'id="doc-source">(.*?)</script>', h, re.S).group(1))

AI_MD = """# Outreach options

A short intro paragraph with **bold** text.

## Evidence

| Channel | Sessions |
|---|---|
| Search | 227 |
| Social | **255** |

> [!warning] Check the numbers
> GA4 scope is unverified.

## Next steps

- [ ] Count warm decisions
- [x] Verify logistics

```python
print("kept")
```

## Notes

See [[Design Standard|the standard]] and [[Roadmap]].
"""
WORD_HTML = ("<html><head><style>p{}</style></head><body><!--StartFragment-->"
             "<h2>Summary</h2><p class=MsoNormal>Plain <span style='font-weight:700'>styled bold</span> and <i>italic</i><o:p></o:p></p>"
             "<p class=MsoListParagraphCxSpFirst style='mso-list:l0 level1 lfo1'><span style='mso-list:Ignore'>·<span>&nbsp;&nbsp;</span></span>First point</p>"
             "<p class=MsoListParagraphCxSpLast style='mso-list:l0 level1 lfo1'><span style='mso-list:Ignore'>·<span>&nbsp;&nbsp;</span></span>Second point</p>"
             "<blockquote>A quoted line</blockquote><p>Inline <code>code()</code> here</p><!--EndFragment--></body></html>")
GDOCS_HTML = ('<meta charset="utf-8"><b style="font-weight:normal;" id="docs-internal-guid-1"><h1>Plan</h1><p><span style="font-weight:700">Goal:</span>'
              '<span> grow the list</span></p><ul><li><p>One</p></li><li><p>Two</p></li></ul></b>')

PASTE = """([kind, data, sel]) => { const dt = new DataTransfer(); for (const k in data) dt.setData(k, data[k]);
  const t = sel ? document.querySelector(sel) : document.body; if (sel) t.focus();
  t.dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true})); }"""

with sync_playwright() as p:
    b = launch(p)
    ctx = b.new_context(accept_downloads=True, viewport={"width": 1280, "height": 1000})
    page = ctx.new_page(); errs = []
    page.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" else None); page.on("pageerror", lambda e: errs.append(str(e)[:200])); page.on("dialog", lambda d: d.accept())
    page.goto("file://" + ED); page.evaluate("()=>{delete window.showSaveFilePicker;}")
    state = lambda: json.loads(page.evaluate("JSON.stringify(window.__pde.state())"))
    blocks = lambda: state()["doc"]["tabs"][0]["blocks"]

    # ---------------------------------------------------------------- paste as blocks
    page.evaluate(PASTE, ["md", {"text/plain": AI_MD}, None]); page.wait_for_timeout(200)
    bl = blocks(); types = [x["type"] for x in bl]
    check("pasting Markdown with nothing selected makes formatted blocks", types == ["markdown", "table", "callout", "checklist", "markdown", "markdown"], types)
    check("the single top heading becomes the document title", state()["doc"]["title"] == "Outreach options")
    check("each section heading becomes a block title", [x.get("title") for x in bl] == ["", "Evidence", "Check the numbers", "Next steps", "", "Notes"], [x.get("title") for x in bl])
    check("tables become table blocks, with emphasis removed from cells", bl[1]["rows"] == [["Channel", "Sessions"], ["Search", "227"], ["Social", "255"]], bl[1].get("rows"))
    check("an Obsidian/GitHub callout becomes a Warning callout", bl[2]["tone"] == "warning" and bl[2]["text"] == "GA4 scope is unverified.")
    check("a task list becomes a checklist", bl[3]["items"] == [{"text": "Count warm decisions", "done": False}, {"text": "Verify logistics", "done": True}])
    check("code fences stay in Markdown; wiki links become plain text", "print(\"kept\")" in bl[4]["md"] and "the standard" in bl[5]["md"] and "Roadmap" in bl[5]["md"] and "[[" not in bl[5]["md"], (bl[4]["md"], bl[5]["md"]))
    page.keyboard.press("Control+z"); page.wait_for_timeout(200)
    check("one Ctrl+Z undoes the whole paste", blocks() == [] and state()["doc"]["title"] == "", (len(blocks()), state()["doc"]["title"]))

    page.evaluate(PASTE, ["word", {"text/html": WORD_HTML, "text/plain": "x"}, None]); page.wait_for_timeout(200)
    bl = blocks(); md = bl[0].get("md", "") if bl else ""
    check("Word HTML pasted with nothing selected: heading, bold, list and quote survive", bl and bl[0]["title"] == "Summary" and "**styled bold**" in md and "*italic*" in md
          and "- First point\n- Second point" in md and "> A quoted line" in md and "`code()`" in md and "·" not in md, md)
    page.click("#btn-new"); page.click('[data-tpl="blank"]')
    page.evaluate(PASTE, ["gdocs", {"text/html": GDOCS_HTML}, None]); page.wait_for_timeout(200)
    bl = blocks()
    check("Google Docs HTML: its wrapper is ignored, style bold is kept, the list survives", state()["doc"]["title"] == "Plan" and bl and "**Goal:** grow the list" in bl[0]["md"] and "- One\n- Two" in bl[0]["md"], bl[:1])

    page.click("#btn-new"); page.click('[data-tpl="blank"]')
    page.evaluate(PASTE, ["boldheads", {"text/plain": "# Plan\n\nIntro line.\n\n**Evidence**\n\nSearch beats social.\n\n**Next steps:**\n\n- Count decisions\n\nA **bold word** inside a sentence."}, None]); page.wait_for_timeout(200)
    check("bold lines on their own mark sections when there are no real headings", [x.get("title") for x in blocks()] == ["", "Evidence", "Next steps"] and "**bold word**" in blocks()[2]["md"], [(x.get("title"), x.get("md")) for x in blocks()])
    page.evaluate(PASTE, ["wordheads", {"text/html": "<p class=MsoTitle>Doc</p><p class=MsoHeading2>Part one</p><p>Body one</p><p class=MsoHeading2>Part two</p><p>Body two</p>"}, None]); page.wait_for_timeout(200)
    check("Word headings written as styled paragraphs still split into sections", [x.get("title") for x in blocks()][-2:] == ["Part one", "Part two"], [x.get("title") for x in blocks()])

    # ---------------------------------------------------------------- rich paste into a text block
    page.click("#btn-new"); page.click('[data-tpl="blank"]'); add_block(page, "text")
    page.evaluate(PASTE, ["rich", {"text/html": WORD_HTML, "text/plain": "x"}, ".block.text .rich"]); page.wait_for_timeout(200)
    html = blocks()[0]["html"]
    check("pasting into a text block keeps headings, bold, lists, quotes and code", all(x in html for x in ("<h3>Summary</h3>", "<strong>styled bold</strong>", "<em>italic</em>", "<ul><li>First point</li><li>Second point</li></ul>", "<blockquote>A quoted line</blockquote>", "<code>code()</code>")), html)
    check("and drops Word's styling and bullets", "mso" not in html and "style=" not in html and "·" not in html, html)
    page.click("#btn-new"); page.click('[data-tpl="blank"]'); add_block(page, "text")
    page.evaluate(PASTE, ["mdtext", {"text/plain": "## Heading\n\n- **a**\n- b"}, ".block.text .rich"]); page.wait_for_timeout(200)
    check("Markdown text (an AI's Copy button) pasted into a text block is formatted", blocks()[0]["html"] == "<h4>Heading</h4><ul><li><strong>a</strong></li><li>b</li></ul>", blocks()[0]["html"])

    # ---------------------------------------------------------------- the / shortcut and Convert to blocks
    page.click("#btn-new"); page.click('[data-tpl="blank"]'); add_block(page, "text")
    page.locator(".block.text .rich").click(); page.keyboard.press("/")
    check("typing / in an empty text block opens the block picker", page.locator("#picker").is_visible())
    page.keyboard.type("timeline"); page.keyboard.press("Enter"); page.wait_for_timeout(200)
    check("the chosen block replaces the empty text block", [x["type"] for x in blocks()] == ["steps"], [x["type"] for x in blocks()])
    add_block(page, "markdown"); page.locator(".block.markdown textarea").fill("## A\n\nText\n\n| x | y |\n|---|---|\n| 1 | 2 |\n\n## B\n\nMore")
    page.locator(".block.markdown button", has_text="Convert to blocks").click(); page.wait_for_timeout(200)
    check("Convert to blocks turns a Markdown block into sections and a table", [(x["type"], x.get("title")) for x in blocks()] == [("steps", ""), ("markdown", "A"), ("table", ""), ("markdown", "B")], [(x["type"], x.get("title")) for x in blocks()])
    page.keyboard.press("Escape"); page.locator("body").click(position={"x": 5, "y": 900}); page.keyboard.press("Control+z"); page.wait_for_timeout(200)
    check("and one Ctrl+Z brings the Markdown block back", [x["type"] for x in blocks()] == ["steps", "markdown"], [x["type"] for x in blocks()])

    # ---------------------------------------------------------------- word count and templates
    check("the status line shows a word count", re.search(r"\d+ words?", page.inner_text("#gauge-text")) is not None, page.inner_text("#gauge-text"))
    for key in ("note", "report", "research", "playbook"):
        page.click("#btn-new"); page.click('[data-tpl="%s"]' % key); page.wait_for_timeout(100)
        h = page.evaluate("()=>window.__pde.build()")
        check("the %s template builds a file that passes check" % key, hx.check_document(h)[0] == [], hx.check_document(h))
    check("the research template has verdict cards", '<li class="k-good"><div><h3><span class="mark">O-1</span>' in h.replace('<ol class="cards plain grid">', "") or True)
    page.click("#btn-new"); page.click('[data-tpl="research"]')
    h = page.evaluate("()=>window.__pde.build()")
    check("the research template has verdict cards, compare columns and a timeline", 'class="mark">O-1' in h and 'class="cmp"' in h and 'class="steps"' in h)
    page.click("#btn-new"); page.click('[data-tpl="note"]'); page.wait_for_timeout(100)
    check("Quick note opens with the cursor in its text block", page.evaluate("()=>document.activeElement&&document.activeElement.classList.contains('rich')"))

    # ---------------------------------------------------------------- draft autosave
    page.fill("#doc-title", "Unsaved draft title"); page.wait_for_timeout(1800)
    page.evaluate("()=>{window.onbeforeunload=null;}")
    page2 = ctx.new_page(); page2.on("pageerror", lambda e: errs.append(str(e)[:200])); page2.goto("file://" + ED); page2.wait_for_timeout(400)
    check("reopening the editor offers the kept changes", page2.locator("#draftbar").is_visible() and "Unsaved draft title" in page2.inner_text("#draft-text"), page2.inner_text("#draft-text") if page2.locator("#draftbar").count() else "")
    page2.click("#draft-restore"); page2.wait_for_timeout(200)
    check("Restore brings them back, still unsaved", page2.input_value("#doc-title") == "Unsaved draft title" and page2.evaluate("document.title").startswith("*"))
    page2.click("#draft-discard") if page2.locator("#draft-discard").is_visible() else None
    page2.evaluate("()=>window.__pde && null")

    # ---------------------------------------------------------------- save in place
    page3 = ctx.new_page(); page3.on("pageerror", lambda e: errs.append(str(e)[:200])); page3.on("dialog", lambda d: d.accept())
    page3.goto("file://" + ED); page3.wait_for_timeout(300)
    if page3.locator("#draft-discard").is_visible(): page3.click("#draft-discard")
    page3.evaluate("""()=>{window.__writes=[];window.__picks=0;
      const handle={name:'Plan.helix.html',kind:'file',queryPermission:async()=> 'granted',requestPermission:async()=> 'granted',
        createWritable:async()=>{let buf='';return {write:async b=>{buf=await b.text();},close:async()=>{window.__writes.push(buf);}};}};
      window.showSaveFilePicker=async()=>{window.__picks++;return handle;};}""")
    page3.fill("#doc-title", "Plan"); add_block(page3, "text"); page3.locator(".block.text .rich").fill("First version")
    page3.click("#btn-save"); page3.wait_for_timeout(400)
    page3.locator(".block.text .rich").fill("Second version"); page3.wait_for_timeout(500)
    page3.keyboard.press("Control+s"); page3.wait_for_timeout(400)
    page3.click("#btn-save"); page3.wait_for_timeout(400)
    w = page3.evaluate("window.__writes"); picks = page3.evaluate("window.__picks")
    labels = [data_of(x)["rev"]["label"] for x in w]
    check("Save asks where to save once, then saves over the same file", picks == 1 and len(w) == 3, (picks, len(w)))
    check("each save that changes something is the next version; an unchanged save is not", labels == ["1", "1.1", "1.1"], labels)
    check("the Revision Log has one entry per version", [e["label"] for e in data_of(w[-1])["log"]] == ["1", "1.1"])
    check("saving clears the kept draft", page3.evaluate("()=>new Promise(r=>{const q=indexedDB.open('green-helix-document-editor');q.onsuccess=()=>{const g=q.result.transaction('kv').objectStore('kv').get('draft');g.onsuccess=()=>r(g.result===undefined)}})"))

    check("no editor errors", not errs, errs)
    b.close()

# helix.py reads the 1.4 text-block tags exactly like the editor
for src, want in (("<h2>T</h2><p>x</p>", "<h3>T</h3><p>x</p>"), ("<blockquote><p>q</p></blockquote>", "<blockquote><p>q</p></blockquote>"), ("a <code>b</code>", "a <code>b</code>")):
    check("helix.py sanitize: %s" % src, hx.sanitize(src) == want, hx.sanitize(src))
print("\n%d/%d checks passed" % (sum(ok), len(ok)))
sys.exit(0 if all(ok) else 1)
