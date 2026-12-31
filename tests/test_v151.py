"""1.5.1: tabs and contents that work without links, long documents, a steady Next button, files from newer versions, refresh."""
from common import *
import base64, copy, hashlib, json, re, subprocess, tempfile
sys.path.insert(0, os.path.join(str(ROOT), "tools"))
import helix as hx
from playwright.sync_api import sync_playwright

T = tempfile.mkdtemp()
ok = []


def check(name, cond, detail=""):
    ok.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else " | " + str(detail)[:600]))


read = lambda f: open(f, encoding="utf-8").read()
data_of = lambda h: json.loads(re.search(r'<script type="application/json" id="doc-source">(.*?)</script>', h, re.S).group(1))
PNG = "iVBORw0KGgoAAAANSUhEUgAAAAoAAAAKCAIAAAACUFjqAAAAEUlEQVR4nGOQcTmBBzGMTGkA36ZNAYYAAAAASUVORK5CYII="
open(T + "/p.png", "wb").write(base64.b64decode(PNG))
wr = lambda n, s: (open(os.path.join(T, n), "w", encoding="utf-8", newline="").write(s), "file://" + os.path.join(T, n))[1]
tool = lambda *a: subprocess.run([sys.executable, TOOL] + list(a), capture_output=True, text=True, cwd=T)
STOP = "()=>document.addEventListener('click',e=>{if(e.target.closest('a'))e.preventDefault()},true)"   # what the iPhone preview does: links go nowhere


def spec(n_tabs=3, per=6):
    tabs = []
    for t in range(n_tabs):
        bl = []
        for k in range(per):
            bl.append({"id": "a%d%05dhead" % (t, k), "type": "heading", "text": "Part %d.%d" % (t + 1, k + 1)})
            bl.append({"id": "a%d%05dtext" % (t, k), "type": "markdown", "title": "Text %d.%d" % (t + 1, k + 1), "md": "\n\n".join("Paragraph %d of a longer text that wraps on a phone screen and gives the page some height." % x for x in range(4 + k % 3))})
        bl.append({"type": "images", "title": "", "items": [{"file": "p.png", "caption": "A picture"}]})
        tabs.append({"id": "atab%04d" % t, "title": "Tab %d" % (t + 1), "blocks": bl})
    tabs[0]["blocks"][1]["md"] += "\n\nSee [the other tab](#t-atab0001), [a part there](#s-a100002head) and [a part here](#s-a000003head)."
    return {"title": "Phone test", "options": {"toc": True}, "tabs": tabs}


html, problems = hx.build_from_spec(spec(), T)
check("builds and passes check", not problems and hx.check_document(html)[0] == [], (problems, hx.check_document(html)))
check("tabs are radio buttons with labels, and no style depends on a tab's link target", 'type="radio" class="tr" name="hx-tab" id="k-atab0000" checked' in html and '.panel:target' not in hx.DOC_CSS and ":has(:target)" not in hx.DOC_CSS)
check("a link to another tab, or into it, becomes a label for that tab; a link in the same tab stays a link",
      html.count('<label class="xl" for="k-atab0001">') == 2 and 'href="#s-a000003head">a part here' in html)
check("a short document does not get the long-document drawing", " data-long" not in html)
long_, _p = hx.build_from_spec(spec(2, 40), T)
check("a document of 60 blocks or more does", "<html lang=\"en\" data-theme=\"green\" data-long>" in long_)
url, lurl = wr("phone.helix.html", html), wr("long.helix.html", long_)

deck, _p = hx.build_from_spec({"title": "Deck", "tabs": [{"blocks": sum(([{"type": "slide", "title": t, "notes": n}, {"type": "stats", "items": [{"value": "1", "label": "x"}]}] for t, n in
                              [("Short", ""), ("A very long slide title that would push everything along the row", "Say this"), ("Mid length title", ""), ("End", "More")]), [])}]}, T)
durl = wr("deck.helix.html", deck)

# ---- files from a newer version
sha = hashlib.sha256(base64.b64decode(PNG)).hexdigest()
d = data_of(html)
aid = "azz12345678"
d["spec"] = "9.9"
d["assets"][aid] = {"name": "cube.png", "type": "image/png", "bytes": len(base64.b64decode(PNG)), "sha256": sha}
HOLO = {"id": "aholo123456", "type": "hologram", "title": "Spin <me>", "depth": 3, "ratio": 1.5, "points": [[1, 2.5], {"img": aid}], "by": {aid: "k"}, "on": True, "none": None}
d["tabs"][1]["blocks"].insert(1, copy.deepcopy(HOLO))
doc, assets, _m, _b = hx.load_data(copy.deepcopy(d), lambda i: {"b64": PNG, "type": "image/png", "hint": "cube.png"} if i == aid else {"b64": base64.b64encode(base64.b64decode(PNG)).decode(), "type": "image/png", "hint": "p.png"})
kept = [b for b in doc["tabs"][1]["blocks"] if b["id"] == "aholo123456"]
check("helix.py keeps a block type it does not know, in place, with every setting and its picture", kept == [HOLO] and list(kept[0]) == list(HOLO) and doc["tabs"][1]["blocks"][1] is kept[0] and aid in assets, kept)
doc["meta"]["rev"]["hash"] = hx.content_hash(doc, assets)
newer = hx.render(doc, assets)
check("and writes it, its picture and the newer version number back", [b for b in data_of(newer)["tabs"][1]["blocks"] if b["type"] == "hologram"] == [HOLO] and data_of(newer)["spec"] == "9.9" and 'id="asset-%s"' % aid in newer)
check("the page says the part is kept, with its title made safe", "made with a newer version of Helix (block type \u201chologram\u201d)" in newer and "<h2>Spin &lt;me&gt;</h2>" in newer)
nurl = wr("newer.helix.html", newer)
r = tool("check", "newer.helix.html")
check("check passes and says the file is newer than the tool", r.returncode == 0 and "made with Helix 9.9, newer than this tool" in r.stdout and "1 block(s)" in r.stdout and "could not be checked" not in r.stdout, r.stdout)
base = data_of(newer)["rev"]["hash"]
P = {"doc": d["id"], "base": base, "ops": [{"op": "set", "id": "a000000text", "md": "Changed"}]}
json.dump(P, open(T + "/p.json", "w"))
r = tool("patch", "newer.helix.html", "p.json", "-o", "out.helix.html")
check("patch refuses a newer file, and says why", r.returncode == 1 and "get the newer helix.py" in r.stdout and not os.path.exists(T + "/out.helix.html"), r.stdout)
r = tool("patch", "newer.helix.html", "p.json", "-o", "out.helix.html", "--force")
check("--force patches it and still keeps the unknown block", r.returncode == 0 and [b for b in data_of(read(T + "/out.helix.html"))["tabs"][1]["blocks"] if b["type"] == "hologram"] == [HOLO], r.stdout[-300:])
json.dump(dict(P, ops=[{"op": "set", "id": "aholo123456", "depth": 4}]), open(T + "/p2.json", "w"))
check("a patch cannot change a block type it does not know", "op 1: block aholo123456 was made with a newer version" in tool("patch", "newer.helix.html", "p2.json", "--force", "-o", "o2.helix.html").stdout)
r = tool("outline", "newer.helix.html"); o = json.loads(r.stdout)
check("outline and get show it", any(b["type"] == "hologram" and b["title"] == "Spin <me>" for t in o["tabs"] for b in t["blocks"]) and json.loads(tool("get", "newer.helix.html", "aholo123456").stdout) is not None)
r = tool("unpack", "newer.helix.html", "un")
check("unpack saves its picture and says what is left out", r.returncode == 0 and "NOTE: 1 block(s)" in r.stdout and os.path.exists(T + "/un/files/cube.png") and "hologram" in read(T + "/un/content.md") and "hologram" not in read(T + "/un/spec.json"), r.stdout)
r = tool("refresh", "newer.helix.html")
check("refresh leaves a newer file alone", r.returncode == 1 and "newer version of Helix" in r.stdout and read(T + "/newer.helix.html") == newer, r.stdout)

# ---- refresh
FX = os.path.join(str(ROOT), "tests", "fixtures")
old = [f for f in sorted(os.listdir(FX)) if f.endswith(".html")]
olds = [f for f in old if data_of(read(os.path.join(FX, f))).get("format") == "helix"]
check("there are older fixtures to refresh", len(olds) >= 1, old)
for f in olds:
    t0 = read(os.path.join(FX, f)); d0 = data_of(t0)
    r = tool("refresh", os.path.join(FX, f), "-o", "fresh.helix.html"); t1 = read(T + "/fresh.helix.html") if r.returncode == 0 else ""
    d1 = data_of(t1) if t1 else {}
    check("refresh %s: new page layout, same content, version and fingerprint" % f, t1 and hx.GENERATOR in t1 and d1["rev"]["n"] == max(1, (d0.get("rev") or {}).get("n", 0)) and hx.check_document(t1)[0] == []
          and (not (d0.get("rev") or {}).get("hash") or d1["rev"]["hash"] == d0["rev"]["hash"]) and d1.get("log") == d0.get("log") and d1.get("modified") == d0.get("modified"), r.stdout)
r = tool("refresh", "phone.helix.html")
check("refresh of a current file changes nothing", r.returncode == 0 and read(T + "/phone.helix.html") == html, r.stdout)
wr("edited.helix.html", html.replace('"title":"Phone test"', '"title":"Changed by hand"'))
r = tool("refresh", "edited.helix.html")
check("refresh refuses a file that does not match its fingerprint", r.returncode == 1 and "was not refreshed" in r.stdout, r.stdout)

with sync_playwright() as p:
    b = launch(p)
    ph = b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True).new_page(); errs = []
    ph.on("pageerror", lambda e: errs.append(str(e)[:200]))
    shown = lambda pg, s: pg.evaluate("s=>[...document.querySelectorAll(s)].filter(e=>e.getClientRects().length).map(e=>e.id||e.textContent)", s)
    ph.goto(url); ph.evaluate(STOP)
    check("phone: the first tab is open, with its chapters", shown(ph, ".panel") == ["t-atab0000"] and ph.locator("#t-atab0000 .chaps label").all_text_contents() == ["All"] + ["Part 1.%d" % k for k in range(1, 7)])
    ph.locator(".tabbar label").nth(2).tap(); ph.wait_for_timeout(200)
    check("phone, links refused: tapping a tab opens it", shown(ph, ".panel") == ["t-atab0002"])
    ph.locator("#t-atab0002 .chaps label").nth(4).tap(); ph.wait_for_timeout(200)
    on = "()=>[...document.querySelectorAll('.chaps label')].filter(e=>e.getClientRects().length&&getComputedStyle(e).backgroundColor==getComputedStyle(document.querySelector('.panel:last-of-type .chaps label:nth-of-type(5)')).backgroundColor).map(e=>e.textContent)"
    check("phone, links refused: tapping a chapter shows only that part and marks it", shown(ph, ".ch h2.group") == ["s-a200003head"] and ph.evaluate(on) == ["Part 3.4"], (shown(ph, ".ch h2.group"), ph.evaluate(on)))
    ph.locator("#t-atab0002 .chnext label:visible").tap(); ph.wait_for_timeout(200)
    check("phone: Next goes to the following chapter", shown(ph, ".ch h2.group") == ["s-a200004head"])
    top = ph.evaluate("()=>document.querySelector('.ch h2.group#s-a200004head').getBoundingClientRect().top")
    check("phone: and it starts near the top of the screen, below the bars", 80 < top < 260, top)
    ph.locator("#t-atab0002 .chaps label").nth(0).tap()
    check("phone: All shows everything again", len(shown(ph, ".ch h2.group")) == 6)
    ph.locator(".tabbar label").nth(0).tap(); ph.locator("label.xl").first.tap(); ph.wait_for_timeout(200)
    check("phone, links refused: a link in the text to another tab opens it", shown(ph, ".panel") == ["t-atab0001"])
    check("phone: no sideways scrolling", ph.evaluate("document.documentElement.scrollWidth<=innerWidth+1"))
    ph.goto(durl); ph.evaluate(STOP)
    head = "()=>getComputedStyle(document.querySelector('header.top')).display!='none'"
    check("phone deck: opens to read, with a Present switch", ph.evaluate(head) and shown(ph, ".hxbar .hxpres") == ["Present"])
    ph.locator(".hxbar .hxpres:visible").tap(); ph.wait_for_timeout(200)
    check("phone deck, links refused: Present shows the slides", not ph.evaluate(head) and len(shown(ph, ".sf")) == 4)
    ph.locator("#slide-2 .sc .hxbtn:visible", has_text="Read view").tap(); ph.wait_for_timeout(200)
    check("phone deck, links refused: Read view goes back", ph.evaluate(head))
    ph.locator(".hx summary").last.tap(); ph.wait_for_timeout(150)
    check("phone deck: the Revision Log shows all its details", ".hxm" not in hx.SLIDE_CSS and ph.evaluate("()=>[...document.querySelectorAll('details.hx[open] .hxp *')].every(e=>getComputedStyle(e).display!=='none')") and ph.locator("details.hx[open] .hxp").count() == 1)
    ph.goto("about:blank"); ph.goto(durl + "#slide-2"); ph.wait_for_timeout(200)
    ph.locator("#slide-2 .sc .hxbtn:visible", has_text="Read view").tap(); ph.wait_for_timeout(300)
    check("phone deck: opened at a slide by a link, Read view still works", ph.evaluate(head))
    ph.locator(".hxbar .hxpres:visible").tap(); ph.wait_for_timeout(300)
    check("phone deck: and Present after that", not ph.evaluate(head))

    pg = b.new_page(viewport={"width": 1440, "height": 900}); pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.goto(url)
    check("desktop: contents in the rail, no chapter row, everything shown", len(shown(pg, ".toc a")) == 12 and not shown(pg, ".chaps") and len(shown(pg, "#t-atab0000 h2.group")) == 6)
    pg.keyboard.press("Tab"); foc = lambda: pg.evaluate("()=>document.activeElement.id")
    pg.focus("#k-atab0000"); pg.keyboard.press("ArrowRight")
    check("desktop: the arrow keys change tabs", shown(pg, ".panel") == ["t-atab0001"] and foc() == "k-atab0001")
    pg.goto(lurl); pg.wait_for_timeout(200)
    off = []
    for k in range(3, 80, 11):
        a = pg.locator(".panel:visible .toc a").nth(k); a.click(); pg.wait_for_timeout(700)
        off.append(round(pg.evaluate("h=>document.getElementById(h).getBoundingClientRect().top", a.get_attribute("href")[1:])))
    check("long document: every contents link lands its section just under the bar", all(40 <= y <= 120 for y in off), off)
    pg.mouse.move(800, 500); pg.locator(".tabbar label").nth(1).click(); pg.wait_for_timeout(300)
    t = pg.evaluate("()=>document.querySelector('.tabbar').getBoundingClientRect().top")
    check("long document: changing tab from far down starts the new tab at its top", shown(pg, ".panel") == ["t-atab0001"] and -5 <= t <= 160 and pg.evaluate("()=>document.querySelector('#s-a100000head').getBoundingClientRect().top") < 320, t)
    z = pg.locator(".panel:visible .zoom summary").last; z.scroll_into_view_if_needed(); pg.wait_for_timeout(200); z.click(); pg.wait_for_timeout(300)
    zb = pg.evaluate("()=>{var r=document.querySelector('.zoom[open] img').getBoundingClientRect();return [r.x,r.y,r.width,r.height].map(Math.round)}")
    check("long document: an enlarged picture covers the whole window", zb == [0, 0, 1440, 900], zb)
    pg.emulate_media(media="print"); pg.goto(lurl)
    check("print: every tab and every part, no bars", len(shown(pg, ".panel")) == 2 and len(shown(pg, "h2.group")) == 80 and not shown(pg, ".tabbar") and not shown(pg, ".chaps") and not shown(pg, ".chnext"))
    pg.set_viewport_size({"width": 700, "height": 900})
    check("print on paper widths: the same", len(shown(pg, "h2.group")) == 80 and not shown(pg, ".chaps"))
    pg.emulate_media(media="screen"); pg.set_viewport_size({"width": 1440, "height": 900})
    xs = []
    for k in range(1, 4):
        pg.goto("about:blank"); pg.goto(durl + "#slide-%d" % k); pg.wait_for_timeout(150)
        xs.append(pg.evaluate("k=>{var r=document.querySelector('#slide-'+k+' .snext').getBoundingClientRect();return [Math.round(r.x),Math.round(r.width)]}", k))
    check("slides: Next is in the same place on every slide, whatever the title or notes", len(set(map(tuple, xs))) == 1, xs)
    check("slides: a long title is cut short in the slide menu button", pg.evaluate("()=>{var s=document.querySelector('#slide-2 .sj>summary');return s.getBoundingClientRect().width}") <= 301)

    # ---- the editor and a newer file
    ed = b.new_page(viewport={"width": 1280, "height": 900}); said = []
    ed.on("pageerror", lambda e: errs.append(str(e)[:200]))
    ans = {"ok": True}
    ed.on("dialog", lambda dl: (said.append(dl.message), dl.accept() if ans["ok"] else dl.dismiss()))
    ed.goto("file://" + ED); ed.wait_for_timeout(300)
    ed.evaluate("t=>window.__pde.load(t)", newer)
    check("the editor writes a newer file back byte for byte like helix.py", ed.evaluate("()=>window.__pde.build()") == newer)
    ed.evaluate("t=>{var d=new DataTransfer();d.items.add(new File([t],'newer.helix.html',{type:'text/html'}));document.dispatchEvent(new DragEvent('drop',{dataTransfer:d,bubbles:true,cancelable:true}))}", newer)
    ed.wait_for_timeout(400)
    note = ed.inner_text("body")
    check("opening a newer file says so, and that its parts are kept", "Helix 9.9" in note and "kept exactly" in note, note[:300])
    ed.locator(".tabbtn").nth(1).click()
    ed.wait_for_timeout(200)
    card = ed.locator(".block.unk")
    check("the block has a card that can be moved or deleted but not edited", card.count() == 1 and "newer version" in card.inner_text() and card.locator("input,textarea,select:not(.mvtab)").count() == 0, card.count())
    ans["ok"] = False; n = len(said)
    ed.click("#btn-copy"); ed.wait_for_timeout(300)
    check("saving asks first, and No means nothing is saved", len(said) == n + 1 and "Save here anyway?" in said[-1], said[-1:])
    ans["ok"] = True
    with ed.expect_download() as dl: ed.click("#btn-copy")
    dl.value.save_as(T + "/saved.helix.html"); sv = data_of(read(T + "/saved.helix.html"))
    check("saving anyway keeps the unknown block, its place, its picture and the version number", sv["tabs"][1]["blocks"][1] == HOLO and sv["spec"] == "9.9" and aid in sv["assets"] and sv["rev"]["hash"] == base, sv["tabs"][1]["blocks"][1])
    ed.evaluate("t=>window.__pde.load(t)", newer); ed.locator(".tabbtn").nth(1).click(); card.locator('[aria-label="Duplicate block"]').click(); card.nth(0).locator('[aria-label="Delete block"]').click()
    d2 = data_of(ed.evaluate("()=>window.__pde.build()"))
    check("deleting one copy of a newer block keeps the picture the other copy uses", aid in d2["assets"] and sum(x["type"] == "hologram" for x in d2["tabs"][1]["blocks"]) == 1)
    card.nth(0).locator('[aria-label="Delete block"]').click()
    d2 = data_of(ed.evaluate("()=>window.__pde.build()"))
    check("deleting the last one removes its picture, and the file says 1.5 again", aid not in d2["assets"] and len(d2["assets"]) == 3 and d2["spec"] == "1.5", (list(d2["assets"]), d2["spec"]))
    ed.evaluate("t=>window.__pde.load(t)", newer)
    ed.evaluate("()=>document.getElementById('btn-slides')&&document.getElementById('btn-slides').click()"); ed.wait_for_timeout(200)
    d3 = data_of(ed.evaluate("()=>window.__pde.build()"))
    hb = [x for t in d3["tabs"] for x in t["blocks"] if x["type"] == "hologram"]
    check("Make slides leaves a newer block whole", len(hb) == 1 and hb[0] == HOLO and any(x["type"] == "slide" for x in d3["tabs"][1]["blocks"]), hb)
    # a file written by an older version, opened and saved, gets the new layout without a new version
    old15 = html.replace('Editor 1.5.1"', 'Editor 1.5"')
    ed.evaluate("t=>window.__pde.load(t)", old15)
    check("opening and saving an older file gives it the new layout and keeps its version and fingerprint", ed.evaluate("()=>window.__pde.build()") == html)
    check("no page errors", errs == [], errs)
    b.close()

print("\n%d/%d checks passed" % (sum(ok), len(ok)))
sys.exit(0 if all(ok) else 1)
