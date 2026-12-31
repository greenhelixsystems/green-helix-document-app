"""1.6: Page view (editing on the finished page), the chart form, and Present from the editor."""
from common import *
import json, re, sys, tempfile
sys.path.insert(0, os.path.join(str(ROOT), "tools"))
import helix as hx
from playwright.sync_api import sync_playwright

T = tempfile.mkdtemp()
ok = []


def check(name, cond, detail=""):
    ok.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else " | " + str(detail)[:700]))


read = lambda f: open(f, encoding="utf-8").read()
data_of = lambda h: json.loads(re.search(r'<script type="application/json" id="doc-source">(.*?)</script>', h, re.S).group(1))
FX = os.path.join(FIX, "inputs")
SPEC = {"title": "Page test", "subtitle": "A subtitle", "options": {"toc": True, "eyebrow": "Eyebrow", "facts": ["One", "Two"], "status": "draft"}, "tabs": [{"id": "atab0001", "title": "First", "blocks": [
    {"id": "ahead00001", "type": "heading", "text": "Group"},
    {"id": "atext00001", "type": "text", "title": "Text", "html": "<p>Hello world</p>"},
    {"id": "amark00001", "type": "markdown", "title": "Notes", "md": "Some **bold** text\n\n- one\n- two"},
    {"id": "acode00001", "type": "markdown", "title": "Code", "md": "Run this:\n\n```sh\nls -l\n```\n\n| a | b |\n|---|---|\n| 1 | 2 |"},
    {"id": "acall00001", "type": "callout", "title": "Mind this", "tone": "note", "text": "First line\nSecond line"},
    {"id": "atabl00001", "type": "table", "title": "Table", "rows": [["Item", "Amount"], ["Rent", "100"], ["", ""], ["Food", "[[Done|good]]"]]},
    {"id": "abars00001", "type": "bars", "title": "Bars", "items": [{"label": "A", "value": "$1,000"}, {"label": "B", "value": "$500", "note": "half"}]},
    {"id": "acard00001", "type": "cards", "title": "Cards", "items": [{"title": "Card one", "body": "Body", "tags": [{"text": "Tag", "tone": "good"}]}, {"title": "Card two", "body": "", "tags": []}]},
    {"id": "acheck0001", "type": "checklist", "title": "List", "items": [{"text": "Do it", "done": False}, {"text": "", "done": False}, {"text": "Third", "done": True}]},
    {"id": "astat00001", "type": "stats", "title": "Stats", "items": [{"value": "5", "label": "five"}]},
    {"id": "aquot00001", "type": "quote", "title": "", "text": "Words", "cite": ""},
    {"id": "acoll00001", "type": "collapsible", "title": "Q", "items": [{"summary": "Why?", "body": "Because\nso"}]},
    {"id": "achar00001", "type": "chart", "title": "Chart", "kind": "column", "rows": [["Month", "Sales", "Costs"], ["Jan", "120", "80"], ["Feb", "150", "95"]]},
    {"id": "aimag00001", "type": "images", "title": "Pictures", "items": [{"file": os.path.join(FX, "small.jpg"), "caption": ""}]}]},
    {"id": "atab0002", "title": "Second", "blocks": [{"id": "asec000001", "type": "text", "title": "", "html": "<p>On tab two</p>"}]}]}
html, problems = hx.build_from_spec(SPEC, FX)
assert not problems, problems
deck, problems = hx.build_from_spec({"title": "Deck", "tabs": [{"blocks": [
    {"id": "aslid00001", "type": "slide", "title": "One", "notes": "Say one", "layout": "title"}, {"id": "aslid00002", "type": "slide", "title": "Two", "notes": "Say two"},
    {"id": "aston00002", "type": "stats", "items": [{"value": "2", "label": "two"}]}, {"id": "aslid00003", "type": "slide", "title": "Three"}]}]}, FX)
assert not problems, problems

with sync_playwright() as p:
    b = launch(p, None)
    errs = []
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True)
    ctx.grant_permissions(["clipboard-read", "clipboard-write"])
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append((str(e) + str(e.stack))[:400])); pg.on("dialog", lambda d: d.accept())
    pg.goto("file://" + ED); pg.wait_for_timeout(300)
    check("a first visit on a computer opens in Page view", pg.evaluate("document.body.classList.contains('pg-page')") and pg.locator("#pgwrap").is_visible() and not pg.locator("#blocks").is_visible())
    build = lambda: pg.evaluate("()=>window.__pde.build()")
    doc = lambda: data_of(build())
    blk = lambda i: [x for t in doc()["tabs"] for x in t["blocks"] if x["id"] == i][0]
    load = lambda h: (pg.evaluate("t=>{window.__pde.load(t)}", h), pg.wait_for_timeout(250))
    P = lambda s: pg.locator("#pgc " + s)
    sel = lambda i: "()=>{var f=null;document.getElementById('pgc').shadowRoot.querySelectorAll('.pgb,.sl').forEach(e=>{if(e.__id==='%s')f=e});return f}" % i
    box = lambda i, s="": pg.evaluate("(" + sel(i) + ")()" + (".querySelector(%s)" % json.dumps(s) if s else "") + ".getBoundingClientRect().toJSON()")

    def click(i, s="", dx=None, dy=None):
        pg.evaluate("(" + sel(i) + ")()" + (".querySelector(%s)" % json.dumps(s) if s else "") + ".scrollIntoView({block:'center'})"); pg.wait_for_timeout(60)
        r = box(i, s); pg.mouse.click(r["x"] + (r["width"] / 2 if dx is None else dx), r["y"] + (r["height"] / 2 if dy is None else dy)); pg.wait_for_timeout(120)

    def retype(i, s, text, commit=True):
        click(i, s); pg.keyboard.press("ControlOrMeta+a"); pg.keyboard.type(text)
        if commit: pg.keyboard.press("Escape"); pg.wait_for_timeout(120)

    load(html)
    check("opening a file and saving it from Page view changes nothing", build() == html)
    check("the page shows the finished document, with tabs, a tick list and the chart", P(".tabbar label").count() == 2 and P(".chart .cv i").count() == 4 and P("img").count() == 1)
    check("pictures on the page come from memory, not as text", pg.evaluate("document.getElementById('pgc').shadowRoot.querySelector('.gallery img').src").startswith("blob:"))
    # typing into each kind of text
    retype("@top", "h1", "New title"); d = doc()
    check("title", d["title"] == "New title" and pg.input_value("#doc-title") == "New title")
    retype("@top", ".sub", "New subtitle"); retype("@top", ".eyebrow", "Above"); retype("@top", ".facts li:nth-child(2)", "Deux"); d = doc()
    check("subtitle, line above the title and facts", (d["subtitle"], d["options"]["eyebrow"], d["options"]["facts"]) == ("New subtitle", "Above", ["One", "Deux"]), d["options"])
    retype("ahead00001", "", "Renamed group"); check("heading", blk("ahead00001")["text"] == "Renamed group")
    retype("atext00001", "h2", "Text title"); retype("atext00001", ".rich", "Plain words"); x = blk("atext00001")
    check("section title and formatted text", x["title"] == "Text title" and "Plain words" in x["html"], x)
    pg.keyboard.press("Escape"); click("atext00001", ".rich"); pg.keyboard.press("ControlOrMeta+a"); pg.locator("#pgbar button", has_text="B").first.click(); pg.wait_for_timeout(100)
    check("the toolbar makes the selected words bold", re.search(r"<(b|strong)>Plain words</", blk("atext00001")["html"]), blk("atext00001")["html"])
    click("amark00001", ".rich li:last-child"); pg.keyboard.press("End"); pg.keyboard.type(" plus"); pg.wait_for_timeout(100)
    check("Markdown edited as formatted text stays Markdown", blk("amark00001")["md"] == "Some **bold** text\n\n- one\n- two plus", blk("amark00001"))
    before = blk("acode00001")["md"]; click("acode00001", "pre")
    check("Markdown with code or a table is edited in the panel instead, unchanged", pg.evaluate("document.activeElement.tagName") == "TEXTAREA" and pg.evaluate("document.activeElement.value") == before and blk("acode00001")["md"] == before)
    pg.keyboard.press("ControlOrMeta+End"); pg.keyboard.type("\n\nDone"); pg.wait_for_timeout(300)
    check("typing in the panel changes the page", "Done" in pg.evaluate("(" + sel("acode00001") + ")().textContent") and blk("acode00001")["md"].endswith("Done"))
    click("acall00001", ".pgpre"); pg.keyboard.press("ControlOrMeta+End"); pg.keyboard.press("Enter"); pg.keyboard.type("Third"); pg.wait_for_timeout(100)
    check("callout paragraphs", blk("acall00001")["text"] == "First line\nSecond line\nThird", blk("acall00001"))
    retype("atabl00001", "tr:nth-child(2) td:nth-child(2)", "250"); check("table cell, counting past an empty row", blk("atabl00001")["rows"][3] == ["Food", "250"] and blk("atabl00001")["rows"][2] == ["", ""], blk("atabl00001")["rows"])
    click("acard00001", "li:nth-child(1) h3 span:last-child"); pg.keyboard.press("ControlOrMeta+a"); pg.keyboard.type("Card uno"); pg.keyboard.press("Escape"); retype("acard00001", "li:nth-child(1) .chip", "Label")
    x = blk("acard00001")["items"][0]; check("card title and tag", (x["title"], x["tags"][0]["text"]) == ("Card uno", "Label"), x)
    retype("acheck0001", "li:nth-child(2) span:last-child", "Third, edited"); check("checklist text skips the empty item", [i["text"] for i in blk("acheck0001")["items"]] == ["Do it", "", "Third, edited"], blk("acheck0001"))
    r = box("acheck0001", "li"); pg.mouse.click(r["x"] + 8, r["y"] + r["height"] / 2); pg.wait_for_timeout(100); check("clicking the box ticks it", blk("acheck0001")["items"][0]["done"] is True)
    click("astat00001"); retype("astat00001", ".pgph[data-ph^=Note]", "a note"); check("an empty optional field appears when the block is selected", blk("astat00001")["items"][0]["note"] == "a note", blk("astat00001"))
    click("aquot00001"); retype("aquot00001", "figcaption", "Someone"); check("quote source", blk("aquot00001")["cite"] == "Someone")
    click("acoll00001", ".pgpre"); pg.keyboard.press("ControlOrMeta+End"); pg.keyboard.type("!"); check("collapsible answer keeps its lines", blk("acoll00001")["items"][0]["body"] == "Because\nso!", blk("acoll00001"))
    click("aimag00001", ".gallery img"); retype("aimag00001", "figcaption", "A caption"); check("picture caption", blk("aimag00001")["items"][0]["caption"] == "A caption")
    retype("achar00001", ".ckey li:nth-child(1) span", "Revenue"); check("chart series name on the page", blk("achar00001")["rows"][0] == ["Month", "Revenue", "Costs"] and P(".chart .ctip").first.text_content().count("Revenue") == 1)
    r = P(".tabbar label").nth(0); r.click(); pg.keyboard.press("ControlOrMeta+a"); pg.keyboard.type("Uno"); pg.wait_for_timeout(100); check("tab name", doc()["tabs"][0]["title"] == "Uno")
    pg.keyboard.press("Escape")
    # Tab moves on; undo and redo
    click("atabl00001", "tr:nth-child(1) td:nth-child(1)"); pg.keyboard.press("Tab"); pg.keyboard.type("77"); pg.wait_for_timeout(600)
    check("the Tab key moves to the next cell", blk("atabl00001")["rows"][1] == ["Rent", "77"], blk("atabl00001")["rows"])
    pg.keyboard.press("ControlOrMeta+z"); pg.wait_for_timeout(200); check("Ctrl+Z while typing undoes it", blk("atabl00001")["rows"][1] == ["Rent", "100"])
    pg.click("#btn-redo"); pg.wait_for_timeout(200); check("Redo brings it back", blk("atabl00001")["rows"][1] == ["Rent", "77"])
    # bars
    click("abars00001", ".bv"); pg.keyboard.press("Escape"); pg.evaluate("(" + sel("abars00001") + ")().scrollIntoView({block:'center'})"); r = box("abars00001", ".br:nth-child(2) .bt")
    pg.mouse.move(r["x"] + r["width"] * .5, r["y"] + 6); pg.mouse.down(); pg.mouse.move(r["x"] + r["width"] * .7, r["y"] + 6, steps=5); pg.mouse.move(r["x"] + r["width"] * .75, r["y"] + 6, steps=3); pg.mouse.up(); pg.wait_for_timeout(150)
    v = blk("abars00001")["items"][1]["value"]; check("dragging the end of a bar changes its value and keeps its $", re.fullmatch(r"\$7[45]0", v), v)
    r = box("abars00001", ".br:nth-child(2) .bt"); pg.mouse.click(r["x"] + 30, r["y"] + 6); pg.wait_for_timeout(100); check("only clicking a bar does not", blk("abars00001")["items"][1]["value"] == v)
    pg.locator("#pgbar .dot.d-good").click(); check("the toolbar colours the selected bar", blk("abars00001")["items"][1].get("tone") == "good")
    pg.locator("#pgbar button", has_text="+ Bar").click(); check("and adds another after it", len(blk("abars00001")["items"]) == 3)
    # tables, tones, half width, order
    click("atabl00001", "tr:nth-child(1) td:nth-child(1)"); pg.locator("#pgbar button", has_text="+ Row").click(); check("+ Row adds a row below the cell", blk("atabl00001")["rows"][2] == ["New row", ""], blk("atabl00001")["rows"])
    click("acall00001", ".ctag"); pg.locator("#pgbar .dot.d-warning").click(); check("callout colour from the toolbar", blk("acall00001")["tone"] == "warning")
    ids = lambda: [x["id"] for x in doc()["tabs"][0]["blocks"]]
    a = ids(); pg.locator('#pgbar [title="Move up"]').click(); pg.wait_for_timeout(100); check("Move up", ids().index("acall00001") == a.index("acall00001") - 1)
    pg.wait_for_timeout(100); g = pg.locator("#pgbar .pggrip").bounding_box(); t = box("acode00001"); pg.mouse.move(g["x"] + 8, g["y"] + 10); pg.mouse.down(); pg.mouse.move(t["x"] + 60, t["y"] + t["height"] - 4, steps=8); pg.mouse.move(t["x"] + 60, t["y"] + t["height"] - 2, steps=3); pg.mouse.up(); pg.wait_for_timeout(150)
    check("dragging by the dots moves the block", ids() == a, (ids(), a))
    # adding, deleting
    n = len(ids()); P(".pgadd button").nth(1).hover(force=True); P(".pgadd button").nth(1).click(); pg.click('[data-pick="chart"]'); pg.wait_for_timeout(200)
    x = doc()["tabs"][0]["blocks"][1]; check("+ Add here puts a filled-in chart at that place, ready to edit", len(ids()) == n + 1 and x["type"] == "chart" and x["rows"][1][0] == "Jan" and pg.locator("#pgblk h2").inner_text() == "Chart", x)
    pg.keyboard.press("Escape"); pg.keyboard.press("Escape"); pg.wait_for_timeout(100); click(x["id"], ".cg"); pg.keyboard.press("Delete"); pg.wait_for_timeout(150); check("Delete removes the selected block", len(ids()) == n and x["id"] not in ids())
    pg.keyboard.press("ControlOrMeta+z"); pg.wait_for_timeout(200); check("and Ctrl+Z brings it back", x["id"] in ids())
    # chart data
    click(x["id"], ".cg"); cell = pg.locator("#pgblk .grid input").first; cell.click()
    pg.evaluate("t=>navigator.clipboard.writeText(t)", "Year\t2024\t2025\nEast\t$1,200\t$1,900\nWest\t$800\t$2,100\nNorth\t$400\t$650"); pg.keyboard.press("ControlOrMeta+v"); pg.wait_for_timeout(250)
    x = blk(x["id"]); check("cells pasted from a spreadsheet replace the chart's numbers", x["rows"] == [["Year", "2024", "2025"], ["East", "$1,200", "$1,900"], ["West", "$800", "$2,100"], ["North", "$400", "$650"]], x["rows"])
    pg.locator("#pgblk button", has_text="Swap rows").click(); check("rows and series can be swapped", blk(x["id"])["rows"][0] == ["Year", "East", "West", "North"])
    pg.locator("#pgblk .grid input").first.click(); pg.evaluate("t=>navigator.clipboard.writeText(t)", "Jan\t10\nFeb\t20"); pg.keyboard.press("ControlOrMeta+v"); pg.wait_for_timeout(250)
    check("numbers pasted without a heading row get one", blk(x["id"])["rows"] == [["", "Series 1"], ["Jan", "10"], ["Feb", "20"]], blk(x["id"])["rows"])
    pg.locator("#pgblk button", has_text="Donut").click(); check("the kind of chart changes", blk(x["id"])["kind"] == "donut" and P(".v-donut circle").count() == 2)
    pg.locator("#pgblk button", has_text="Line").click(); pg.fill('#pgblk [aria-label="Target value"]', "15"); pg.fill('#pgblk [aria-label="Target name"]', "Goal"); pg.fill('#pgblk [aria-label="Note under the chart"]', "Source: us"); pg.wait_for_timeout(300)
    y = blk(x["id"]); check("target line and note", y["target"] == {"value": "15", "label": "Goal"} and y["note"] == "Source: us" and P(".ctl").count() == 1, y)
    pg.locator("#pgblk button", has_text="Make it a table").click(); y = blk(x["id"]); check("a chart becomes a table with the same rows", y["type"] == "table" and y["rows"][1] == ["Jan", "10"] and set(y) == {"id", "type", "title", "half", "rows"}, y)
    pg.locator("#pgblk button", has_text="Make a chart of it").click(); check("and back", blk(x["id"])["type"] == "chart" and blk(x["id"])["rows"][2] == ["Feb", "20"])
    # pasting and dropping on the page
    click("ahead00001"); pg.keyboard.press("Escape"); pg.keyboard.press("Escape"); pg.wait_for_timeout(80); click("astat00001", ".stat", 5, 5); n = len(ids())
    pg.evaluate("t=>navigator.clipboard.writeText(t)", "## Pasted part\n\nWith text"); pg.keyboard.press("ControlOrMeta+v"); pg.wait_for_timeout(250)
    check("text pasted with a block selected becomes blocks right after it", len(ids()) == n + 1 and doc()["tabs"][0]["blocks"][ids().index("astat00001") + 1]["title"] == "Pasted part", ids())
    drop = """([i,y,name])=>{var f=null;document.getElementById('pgc').shadowRoot.querySelectorAll('.pgb').forEach(e=>{if(e.__id===i)f=e});f.scrollIntoView({block:'center'});var r=f.getBoundingClientRect(),d=new DataTransfer();d.items.add(new File([new Uint8Array([137,80,78,71])],name,{type:'image/png'}));
      var o={dataTransfer:d,bubbles:true,composed:true,cancelable:true,clientX:r.x+30,clientY:r.y+r.height*y};f.dispatchEvent(new DragEvent('dragover',o));f.dispatchEvent(new DragEvent('drop',o))}"""
    pg.evaluate(drop, ["aimag00001", .5, "in.png"]); pg.wait_for_timeout(300); check("a picture dropped on a pictures block joins it", len(blk("aimag00001")["items"]) == 2)
    n = len(ids()); pg.evaluate(drop, ["ahead00001", .9, "between.png"]); pg.wait_for_timeout(300); x = doc()["tabs"][0]["blocks"][1]
    check("a picture dropped between blocks gets its own block there", len(ids()) == n + 1 and x["type"] == "images", (ids(), x))
    # tabs, moving between tabs, deck, Preview, Blocks
    click("aquot00001", "blockquote"); pg.select_option('#pgblk [aria-label="Move this block to another tab"]', "1"); check("a block moves to another tab", "aquot00001" not in ids() and doc()["tabs"][1]["blocks"][-1]["id"] == "aquot00001")
    P(".tabbar label").nth(1).click(); pg.wait_for_timeout(150); check("clicking a tab opens it", P(".rich").first.inner_text() == "On tab two")
    pg.click("#btn-preview"); pg.wait_for_timeout(300); check("Preview still shows the finished file", pg.locator("#preview").is_visible() and not pg.locator("#pgwrap").is_visible()); pg.click("#btn-preview"); pg.wait_for_timeout(200)
    check("and Back returns to the page", pg.locator("#pgwrap").is_visible() and P(".rich").first.inner_text() == "On tab two")
    w = build(); pg.click('#view-seg [data-view="blocks"]'); pg.wait_for_timeout(200); check("Blocks view shows the same document as blocks", pg.locator(".block").count() == 2 and pg.locator("#doc-title").is_visible() and pg.locator("#tabstrip").is_visible() and build() == w)
    pg.reload(); pg.wait_for_timeout(300); check("the choice of view is remembered", not pg.evaluate("document.body.classList.contains('pg-page')"))
    pg.click('[data-add="table"]'); pg.fill(".block.table .grid input >> nth=0", "Month"); pg.locator(".block.table button", has_text="Make a chart of it").click(); pg.wait_for_timeout(150)
    check("Blocks view: the chart form shows the chart above its numbers", pg.locator(".block.chart .chartpv").count() == 1 and pg.locator(".block.chart .grid").count() == 1)
    pg.locator(".block.chart .grid input").nth(4).fill("12"); pg.wait_for_timeout(100); check("Blocks view: the chart follows the numbers as they are typed", pg.locator(".block.chart .chartpv .cv i").count() == 1)
    pg.click('#view-seg [data-view="page"]'); load(deck)
    check("a deck shows its slides as slides, one under the other", P(".sl").count() == 3 and "Slide 2" in P(".sl").nth(1).get_attribute("data-n") and "has notes" in P(".sl").nth(1).get_attribute("data-n"))
    retype("aslid00002", "h2", "Deux"); check("slide titles are typed on the slide", blk("aslid00002")["title"] == "Deux")
    click("aslid00002", ".sf", 20, 20); pg.locator("#pgbar button", has_text="+ Block").click(); pg.click('[data-pick="quote"]'); pg.wait_for_timeout(150); check("+ Block adds to the end of the slide", [x["type"] for x in doc()["tabs"][0]["blocks"]] == ["slide", "slide", "stats", "quote", "slide"])
    pg.keyboard.press("Escape"); click("aslid00002", ".sf", 20, 20); pg.locator('#pgbar [title="Move up"]').click(); pg.wait_for_timeout(100); check("a slide moves with everything on it", [x["type"] for x in doc()["tabs"][0]["blocks"]] == ["slide", "stats", "quote", "slide", "slide"] and ids()[0] == "aslid00002", ids())
    pg.fill('#pgblk [aria-label="Speaker notes"]', "New notes"); check("speaker notes are in the panel", blk("aslid00002")["notes"] == "New notes")
    with pg.expect_download() as dl: pg.click("#btn-copy")
    dl.value.save_as(T + "/deck.helix.html"); f = read(T + "/deck.helix.html"); check("the edited deck passes helix.py check and is written as helix.py would write it", hx.check_document(f)[0] == [], hx.check_document(f))

    # ---- Present
    load(deck); pg.evaluate("Object.defineProperty(screen,'isExtended',{get:()=>window.__two===true,configurable:true});window.getScreenDetails=undefined"); before = build()
    pg.click("#btn-present"); pg.wait_for_timeout(600); fr = pg.query_selector("#showfr").content_frame(); at = lambda: fr.evaluate("Math.round(scrollY/innerHeight)+1")
    check("Present fills the screen with the first slide", at() == 1 and pg.evaluate("!!document.fullscreenElement"))
    check("one screen: only the Notes button, as in the file", fr.evaluate("[...document.querySelectorAll('.hx2')].every(e=>getComputedStyle(e).display==='none')") and fr.locator("#slide-1 .snotes>summary").is_visible())
    pg.keyboard.press("ArrowRight"); pg.wait_for_timeout(200); one = at(); pg.keyboard.press("Space"); pg.wait_for_timeout(200); two = at(); pg.keyboard.press("PageUp"); pg.wait_for_timeout(200)
    check("arrow keys, Space and Page Up move one slide", (one, two, at()) == (2, 3, 2), (one, two, at()))
    pg.evaluate("window.__two=true;screen.dispatchEvent(new Event('change'))"); pg.wait_for_timeout(100)
    check("plugging in a second screen brings up its button", fr.locator("#slide-2 .hx2").is_visible() and fr.locator("#slide-2 .hx2").inner_text() == "Use second screen")
    with ctx.expect_page() as pi: fr.locator("#slide-2 .hx2").click()
    w = pi.value; w.wait_for_timeout(1300); w.on("pageerror", lambda e: errs.append("notes " + str(e)))
    check("the notes window shows this slide's notes, both slides and the count", w.inner_text("#notes") == "Say two" and w.inner_text("#count") == "2 / 3" and "Two" in w.locator("#now h2").inner_text() and "Three" in w.locator("#next h2").inner_text())
    check("the show goes on when the browser leaves full screen for it", pg.query_selector("#showfr") is not None and not fr.locator("#slide-2 .hx2").is_visible())
    w.keyboard.press("ArrowLeft"); w.wait_for_timeout(200); a = at(); w.click("#fwd"); w.wait_for_timeout(200); check("arrows and buttons there move the slides", (a, at(), w.inner_text("#count")) == (1, 2, "2 / 3"), (a, at()))
    fr.evaluate("scrollTo(0,innerHeight*2)"); pg.wait_for_timeout(500); check("scrolling the slides moves the notes", w.inner_text("#count") == "3 / 3" and w.inner_text("#notes") == "No notes for this slide.", w.inner_text("#count"))
    s0 = w.evaluate("getComputedStyle(document.getElementById('notes')).fontSize"); w.click("#big"); check("the notes can be made larger", float(w.evaluate("getComputedStyle(document.getElementById('notes')).fontSize")[:-2]) > float(s0[:-2]))
    w.click("#end"); pg.wait_for_timeout(300); check("End closes both and returns to that slide", pg.query_selector("#showfr") is None and len(ctx.pages) == 1 and pg.locator("#pgblk h2").inner_text() == "Slide 3")
    check("presenting does not change the document", build() == before)
    load(html); check("no Present button without slides", not pg.locator("#btn-present").is_visible())
    # ---- a phone, and the Dashboard's frame
    ph = b.new_context(viewport={"width": 390, "height": 800}, has_touch=True).new_page(); ph.on("pageerror", lambda e: errs.append("phone " + str(e))); ph.goto("file://" + ED); ph.wait_for_timeout(200)
    check("a phone opens in Blocks view", not ph.evaluate("document.body.classList.contains('pg-page')"))
    ph.click('#view-seg [data-view="page"]'); ph.evaluate("t=>{window.__pde.load(t)}", html); ph.wait_for_timeout(200); ph.locator("#pgc h2.group").first.tap(); ph.wait_for_timeout(100); ph.click("#pgpanel"); ph.wait_for_timeout(100)
    check("Page view works there too, with the panel as a sheet", ph.locator("#pgside").is_visible() and ph.locator("#pgblk h2").inner_text() == "Heading" and ph.evaluate("document.documentElement.scrollWidth<=innerWidth+1"))
    hp = b.new_page(viewport={"width": 1200, "height": 900}); hp.on("pageerror", lambda e: errs.append("frame " + str(e)))
    host = T + "/host.html"; open(host, "w", encoding="utf-8").write('<!doctype html><iframe id="f" sandbox="allow-scripts" style="width:1150px;height:800px" src="' + Path(ED).as_uri() + '"></iframe><script>window.got=[];addEventListener("message",e=>got.push(e.data));window.send=(type,v)=>f.contentWindow.postMessage(Object.assign({bridge:"green-helix-dashboard",channel:"c1",type},v||{}),"*")</script>')
    hp.goto(Path(host).as_uri()); hp.wait_for_timeout(700); hf = hp.query_selector("#f").content_frame()
    cd = json.loads(re.search(r'id="doc-source">(.*?)</script>', open(str(ROOT) + "/examples/charts/Garden-Year-in-Charts_v1.helix.html", encoding="utf-8").read(), re.S).group(1))
    hp.evaluate("send('theme',{theme:'light'})"); hp.evaluate("d=>send('load',{bundle:{document:d,media:{}},preview:false})", cd); hp.wait_for_timeout(400)
    seen = lambda sel: hf.evaluate("s=>[...new Set([...document.querySelectorAll(s)].map(e=>e.getAttribute('data-theme')))].join()", sel)
    was = seen(".chartpv"); hp.evaluate("send('theme',{theme:'dark'})"); hp.wait_for_timeout(200)
    check("in a host's frame the chart above its numbers follows the host's theme at once", was == "light" and seen(".chartpv") == "dark", (was, seen(".chartpv")))
    hp.evaluate("send('view',{value:'page'})"); hp.wait_for_timeout(300); was = seen("#pgc"); hp.evaluate("send('theme',{theme:'green'})"); hp.wait_for_timeout(200)
    check("and so does Page view", was == "dark" and seen("#pgc") == "green" and hf.evaluate("document.body.classList.contains('pg-page')"), (was, seen("#pgc")))
    tall = lambda: [m["height"] for m in hp.evaluate("got") if m["type"] == "height"]
    follow = "addEventListener('message',e=>{if(e.data&&e.data.type==='height'&&window.fit)f.style.height=e.data.height+'px'})"; hp.evaluate(follow)
    n = len(tall()); hp.evaluate("window.fit=true;send('preview',{value:true})"); hp.wait_for_timeout(700); a = tall()
    check("the preview opened from Page view tells the host its height, and settles", n < len(a) <= n + 2 and hf.evaluate("document.documentElement.scrollHeight<=innerHeight+1"), a)
    shows = lambda: hf.evaluate("[document.body.classList.contains('previewing'),document.getElementById('embedded-preview').shadowRoot.querySelectorAll('.chart').length>0,document.getElementById('pgc').getClientRects().length]")
    hp.evaluate("send('view',{value:'blocks'})"); hp.wait_for_timeout(200); one = shows(); hp.evaluate("send('view',{value:'page'})"); hp.wait_for_timeout(300)
    check("choosing a view while the preview is open keeps the preview open", one == [True, True, 0] and shows() == [True, True, 0], (one, shows()))
    a = tall(); hp.evaluate("window.fit=false;f.style.height='800px';send('preview',{value:false})"); hp.wait_for_timeout(400)
    check("back in Page view it sends none, because that view scrolls inside the frame", len(tall()) == len(a) and hf.evaluate("document.body.classList.contains('pg-page')"), tall())
    check("no page errors", errs == [], errs)
    b.close()

print("\n%d/%d checks passed" % (sum(ok), len(ok)))
sys.exit(0 if all(ok) else 1)
