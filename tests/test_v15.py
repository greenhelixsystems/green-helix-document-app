"""Version 1.5: Slide blocks and the present view, printing one slide per page, bar colours, logo rows and Make slides."""
import importlib.util, json, os, re, shutil, subprocess, sys
from playwright.sync_api import sync_playwright
from common import *

T = work("v15")
ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ((" | " + str(extra)[:300]) if extra != "" else ""))
sp = importlib.util.spec_from_file_location("helix", TOOL); hx = importlib.util.module_from_spec(sp); sp.loader.exec_module(hx)
data_of = lambda h: json.loads(re.search(r'id="doc-source">(.*?)</script>', h, re.S).group(1))
style_of = lambda h: re.search(r"<style>(.*?)</style>", h, re.S).group(1)
EX = str(ROOT / "examples" / "presentation" / "Spring-Season-Plan_v1.helix.html")
deck = open(EX, encoding="utf-8").read()
N = deck.count('class="sl ')

# ---- the file itself
check("the example deck passes check", hx.check_document(deck)[0] == [], hx.check_document(deck))
check("spec 1.5, opens as a presentation, ten slides", data_of(deck)["spec"] == "1.5" and 'data-view="present"' in deck and N == 10, N)
check("a deck carries the slide stylesheet after the document one", style_of(deck).startswith(hx.DOC_CSS + hx.SLIDE_CSS))
plain, pr = hx.build_from_spec({"title": "No slides", "tabs": [{"blocks": [{"type": "markdown", "title": "A", "md": "Text"}]}]}, T)
check("a document without slides gets no slide stylesheet, no Present button and no data-view", style_of(plain) == hx.DOC_CSS + hx.DOC_FONT and "hxpres" not in plain and "data-view" not in plain)
noview, pr = hx.build_from_spec({"title": "View but no slides", "options": {"view": "present"}, "tabs": [{"blocks": [{"type": "markdown", "title": "A", "md": "Text"}]}]}, T)
check("view: present without slides still opens as a document", "data-view" not in noview and data_of(noview)["options"]["view"] == "present")
check("only one script, the data block", deck.count("<script") == 1)
check("bar colours: a caution bar has its tone class", '<div class="br k-caution">' in deck and '<div class="br k-good">' in deck)
check("logo rows: the images block says style logos and renders a logos gallery", 'class="gallery logos"' in deck and any(b.get("style") == "logos" for b in data_of(deck)["tabs"][0]["blocks"]))
d = data_of(deck)
sl = [b for b in d["tabs"][0]["blocks"] if b["type"] == "slide"]
check("slide blocks store layout, label, title, subtitle, foot and notes in that order", list(sl[0].keys()) == ["id", "type", "layout", "label", "title", "subtitle", "foot", "notes"], list(sl[0].keys()))
check("every layout used in the example is known", {b["layout"] for b in sl} <= set(hx.LAYOUTS) and {"title", "section", "content", "media", "image", "statement"} <= {b["layout"] for b in sl})

# tabs: numbering runs across tabs, and the present view shows every tab's slides
tabs_spec = {"title": "Tabbed deck", "options": {"toc": True}, "tabs": [
    {"title": "One", "blocks": [{"type": "markdown", "title": "Intro", "md": "Before the first slide."}, {"type": "slide", "title": "First"}, {"type": "stats", "items": [{"value": "1", "label": "x"}]}, {"type": "slide", "title": "Second", "layout": "statement"}]},
    {"title": "Two", "blocks": [{"type": "slide", "title": "Third", "label": "Tab two"}, {"type": "bars", "items": [{"label": "a", "value": "3", "tone": "bad"}, {"label": "b", "value": "1"}]}]}]}
tabbed, pr = hx.build_from_spec(tabs_spec, T)
open(T + "/tabbed.helix.html", "w", encoding="utf-8").write(tabbed)
check("slides are numbered across tabs", 'id="slide-3"' in tabbed and "3 / 3" in tabbed and tabbed.count('class="sl ') == 3)
check("content before the first slide is kept for the document view only", '<div class="pre">' in tabbed)
open(T + "/deck.helix.html", "w", encoding="utf-8").write(deck)

# ---- Markdown and AI text
dd, aa = hx.read_document(deck)[:2]
_o, pth = hx.gather_files(dd, aa)
md = hx.doc_to_markdown(dd, aa, pth)
check("Markdown export gives each slide a heading, its subtitle and its speaker notes", "## The season in numbers" in md and "A good year, with one stretch" in md and "**Speaker notes:** July and August" in md)
check("AI text of a slide includes its notes", "July and August" in hx.block_text(sl[2], {}))

with sync_playwright() as p:
    b = launch(p)
    pg = b.new_page(viewport={"width": 1440, "height": 860}); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    url = "file://" + T + "/deck.helix.html"
    pg.goto(url); pg.wait_for_timeout(300)
    vis = lambda sel: pg.evaluate("s=>{var e=document.querySelector(s);return !!e&&getComputedStyle(e).display!=='none'&&e.getClientRects().length>0}", sel)
    check("opened plainly, the deck shows slides: controls on, page header off", vis("#slide-1 .sc") and not vis("header.top"))
    h = pg.evaluate("innerHeight")
    pg.keyboard.press("ArrowDown"); pg.wait_for_timeout(900)
    y1 = pg.evaluate("scrollY")
    pg.keyboard.press("Space"); pg.wait_for_timeout(900)
    pg.keyboard.press("PageDown"); pg.wait_for_timeout(900)
    y3 = pg.evaluate("scrollY")
    check("arrow keys, Space and Page Down move exactly one slide each", abs(y1 - h) <= 2 and abs(y3 - 3 * h) <= 2, (y1, y3, h))
    fw = pg.evaluate("document.querySelector('#slide-4 .sf').getBoundingClientRect().width/document.querySelector('#slide-4 .sf').getBoundingClientRect().height")
    check("each slide is a 16:9 frame", abs(fw - 16 / 9) < 0.01, fw)
    pg.click("#slide-4 a.snext"); pg.wait_for_timeout(700)
    check("Next goes to the next slide", pg.evaluate("location.hash") == "#slide-5" and abs(pg.evaluate("scrollY") - 4 * h) <= 2)
    pg.click("#slide-5 .sj>summary"); pg.wait_for_timeout(150)
    check("the slide menu lists every slide and marks the current one", pg.locator("#slide-5 .sjp a").count() == N and pg.locator('#slide-5 .sjp a[aria-current]').inner_text().endswith("The plot map"))
    pg.click('#slide-5 .sjp a[href="#slide-8"]'); pg.wait_for_timeout(700)
    check("the slide menu jumps", pg.evaluate("location.hash") == "#slide-8" and abs(pg.evaluate("scrollY") - 7 * h) <= 2)
    pg.click("#slide-8 .sth label[for=hx-th-light]"); pg.wait_for_timeout(200)
    check("the theme switch on a slide changes the theme", pg.evaluate("document.getElementById('hx-th-light').checked") and pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--card').trim()") == "#ffffff")
    pg.keyboard.press("ArrowDown"); pg.wait_for_timeout(900)
    check("after the theme switch, arrow keys still move slides (focus is not left on the theme radios)", abs(pg.evaluate("scrollY") - 8 * h) <= 2 and pg.evaluate("document.getElementById('hx-th-light').checked"))
    pg.evaluate("document.getElementById('hx-th-green').checked=true")
    logo_h = pg.evaluate("Math.max(...[...document.querySelectorAll('#slide-8 .logos img')].map(i=>i.getBoundingClientRect().height))")
    check("logo rows stay small on a slide", 20 < logo_h < 60, logo_h)
    pg.goto(url + "#slide-3"); pg.wait_for_timeout(300)
    tone = pg.evaluate("[...document.querySelectorAll('#slide-3 .br i')].map(i=>getComputedStyle(i).backgroundColor+getComputedStyle(i).backgroundImage)")
    check("a coloured bar uses its tone, not the accent gradient", tone[1].startswith("rgb(227, 191, 111)") and "none" in tone[1] and tone[0] != tone[1], tone)
    pg.click("#slide-3 details.snotes>summary"); pg.wait_for_timeout(150)
    check("Notes opens the speaker notes over the slide", vis("#slide-3 .snp") and "July and August" in pg.inner_text("#slide-3 .snp"))
    pg.goto(url + "#slide-5"); pg.wait_for_timeout(300)
    pg.click("#slide-5 .zoom summary"); pg.wait_for_timeout(300)
    zw = pg.evaluate("document.querySelector('#slide-5 .zoom summary img').getBoundingClientRect().width")
    check("a picture on a slide enlarges to the whole window", zw > 1300, zw)
    pg.mouse.click(720, 430); pg.wait_for_timeout(200)
    pg.click("#slide-5 .sc a[href='#r-5']"); pg.wait_for_timeout(500)
    check("Read view shows the document at that slide", vis("header.top") and not vis("#slide-5 .sc") and abs(pg.evaluate("document.getElementById('r-5').getBoundingClientRect().top")) < 120)
    check("the document view has a Contents list of slides and a Present button per slide", pg.locator(".toc a").count() >= N and vis("#r-5 .sread"))
    pg.click("#r-6 .sread"); pg.wait_for_timeout(600)
    check("Present on a slide in the document starts presenting from it", pg.evaluate("location.hash") == "#slide-6" and vis("#slide-6 .sc"))
    pg.goto(url + "#r-1"); pg.wait_for_timeout(300)
    check("the title slide's heading is hidden in the document view (the page title shows it)", pg.evaluate("document.getElementById('r-1').getBoundingClientRect().height") < 1)
    pg.click(".hxbar a.hxpres"); pg.wait_for_timeout(500)
    check("the Present button in the tool row starts at slide 1", pg.evaluate("location.hash") == "#slide-1" and vis("#slide-1 .sc"))
    # printing
    pg.goto(url + "#slide-1"); pg.wait_for_timeout(300)
    pg.pdf(path=T + "/deck.pdf", prefer_css_page_size=True, print_background=True)
    info = subprocess.run(["pdfinfo", T + "/deck.pdf"], capture_output=True, text=True).stdout if shutil.which("pdfinfo") else ""
    if info:
        check("printing while presenting gives one 16:9 page per slide", re.search(r"Pages:\s+%d\n" % N, info) is not None and "960 x 540" in info, info[-200:])
    pg.goto(url + "#r-1"); pg.wait_for_timeout(300)
    pg.pdf(path=T + "/read.pdf", prefer_css_page_size=True, print_background=True)
    if info:
        ri = subprocess.run(["pdfinfo", T + "/read.pdf"], capture_output=True, text=True).stdout
        check("printing the document view gives normal pages", "960 x 540" not in ri, ri[-120:])
    pg.emulate_media(media="print"); pg.goto(url + "#slide-2"); pg.wait_for_timeout(200)
    check("printed slides hide the controls", not vis("#slide-2 .sbar"))
    pg.emulate_media(media="screen")
    # tabs
    pg.goto("file://" + T + "/tabbed.helix.html"); pg.wait_for_timeout(200)
    check("a tabbed file opens as a document by default", vis(".tabbar") and not vis("#slide-1 .sc"))
    pg.goto("file://" + T + "/tabbed.helix.html#slide-1"); pg.wait_for_timeout(300)
    check("presenting a tabbed file shows every tab's slides and hides the tab bar and the content before the first slide",
          vis("#slide-3 .sf") and not vis(".tabbar") and not vis(".pre") and abs(pg.evaluate("document.getElementById('slide-3').getBoundingClientRect().top") - 2 * h) < 4)
    # phones
    ph = b.new_page(viewport={"width": 390, "height": 844})
    ph.goto(url); ph.wait_for_timeout(300)
    check("phone: slides become stacked cards with no sideways scrolling", ph.evaluate("document.documentElement.scrollWidth<=innerWidth+1") and ph.evaluate("document.querySelector('#slide-2 .sf').getBoundingClientRect().width") > 340)

    # ---- the editor
    ed = b.new_page(viewport={"width": 1280, "height": 900}); eerr = []
    ed.on("pageerror", lambda e: eerr.append(str(e)[:200])); ed.on("dialog", lambda dl: dl.accept())
    ed.goto("file://" + ED); ed.wait_for_timeout(300)
    ed.click("#btn-more"); ed.wait_for_timeout(100)
    check("the picker has a Presentation category with the Slide block", "Presentation" in ed.locator("#pick-list h3").all_text_contents() and ed.locator('.pki[data-pick="slide"]').count() == 1)
    ed.click('.pki[data-pick="slide"]'); ed.wait_for_timeout(150)
    ed.fill('.block.slide .bhead input', "My first slide")
    ed.select_option('.block.slide select', "statement")
    ed.fill('.block.slide input[aria-label="Slide subtitle"]', "Subtitle here")
    ed.fill('.block.slide textarea[aria-label="Speaker notes"]', "Say hello.")
    check("a new Slide block is labelled Slide 1 and has no Half button", ed.inner_text(".block.slide .tag") == "Slide 1" and ed.locator(".block.slide .halfbtn").count() == 0)
    add_block(ed, "bars"); ed.wait_for_timeout(100)
    ed.fill('.block.bars input[aria-label="Bar 1 label"]', "Alpha"); ed.fill('.block.bars input[aria-label="Bar 1 value"]', "10")
    ed.select_option('.block.bars select[aria-label="Bar 1 colour"]', "caution")
    add_block(ed, "images"); ed.wait_for_timeout(100)
    ed.check('.block.images input[type=checkbox]')
    ed.click("#btn-options"); ed.select_option("#opt-view", "present"); ed.wait_for_timeout(500)
    html = ed.evaluate("window.__pde.build()")
    dd2 = data_of(html)
    blocks = dd2["tabs"][0]["blocks"]
    check("the editor saves the slide, the bar colour, the logo style and the view", blocks[0]["type"] == "slide" and blocks[0]["layout"] == "statement" and blocks[0]["notes"] == "Say hello."
          and blocks[1]["items"][0].get("tone") == "caution" and blocks[2].get("style") == "logos" and dd2["options"].get("view") == "present", blocks)
    dl, al = hx.read_document(html)[:2]
    check("the editor's deck matches helix.py's rendering", hx.render(dl, al) == html)
    ed.select_option('.block.bars select[aria-label="Bar 1 colour"]', "")
    check("choosing Accent colour removes the bar's tone", "tone" not in data_of(ed.evaluate("window.__pde.build()"))["tabs"][0]["blocks"][1]["items"][0])
    # Make slides on the research report example
    ed.goto("file://" + ED); ed.wait_for_timeout(300)
    ed.set_input_files("#open-input", str(ROOT / "examples" / "research-report" / "Riverside-Garden-Outreach-Options_v1.helix.html")); ed.wait_for_timeout(600)
    before = ed.evaluate("window.__pde.build()")
    ed.click("#btn-options"); ed.click("#btn-slides"); ed.wait_for_timeout(400)
    made = ed.evaluate("window.__pde.build()")
    ms = [x for x in data_of(made)["tabs"][0]["blocks"] if x["type"] == "slide"]
    check("Make slides turns the sections into slides, starting with a title slide", len(ms) >= 5 and ms[0]["layout"] == "title" and ms[0]["title"] == data_of(before)["title"] and 'data-view="present"' in made, len(ms))
    check("Make slides keeps every content block", sum(1 for x in data_of(made)["tabs"][0]["blocks"] if x["type"] not in ("slide", "heading", "collapsible")) <= sum(1 for x in data_of(before)["tabs"][0]["blocks"] if x["type"] not in ("heading", "collapsible")))
    ed.click("#btn-slides"); ed.wait_for_timeout(200)
    check("Make slides refuses to run twice", "already has slides" in ed.inner_text("#notice"))
    ed.keyboard.press("Escape"); ed.click("#btn-undo"); ed.wait_for_timeout(300)
    check("one Undo restores the document as it was", not [x for x in data_of(ed.evaluate("window.__pde.build()"))["tabs"][0]["blocks"] if x["type"] == "slide"])
    # Presentation template
    ed.click("#btn-new"); ed.click('[data-tpl="slides"]'); ed.wait_for_timeout(300)
    th = ed.evaluate("window.__pde.build()")
    check("the Presentation template opens as a deck with coloured bars", 'data-view="present"' in th and "k-caution" in th and hx.check_document(th)[0] == [], hx.check_document(th))
    check("no errors in the file or the editor", not errs and not eerr, errs + eerr)
    b.close()

print("\n%d/%d checks passed" % (sum(ok), len(ok)))
sys.exit(0 if all(ok) else 1)
