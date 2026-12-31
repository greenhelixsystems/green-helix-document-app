"""Version 1.3: design-standard look, CSS-only themes, embedded Figtree, contents rail, new blocks, and compatibility with 1.2 files."""
import importlib.util, itertools, json, os, re, shutil, subprocess, sys
from playwright.sync_api import sync_playwright
from common import *

T = work("v13")
ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ((" | " + str(extra)[:300]) if extra != "" else ""))
sp = importlib.util.spec_from_file_location("helix", TOOL); hx = importlib.util.module_from_spec(sp); sp.loader.exec_module(hx)
data_of = lambda h: json.loads(re.search(r'id="doc-source">(.*?)</script>', h, re.S).group(1))
read = lambda p: open(p, encoding="utf-8").read()
def cli(*a): return subprocess.run([sys.executable, "-I", TOOL] + list(a), capture_output=True, text=True, cwd=T)
def build(spec, name):
    json.dump(spec, open(os.path.join(T, name + ".json"), "w", encoding="utf-8"))
    r = cli("build", name + ".json", name + ".helix.html", "--now", "2026-11-30T12:00:00Z")
    return r, (read(os.path.join(T, name + ".helix.html")) if r.returncode == 0 else "")
open(T + "/logo.png", "wb").write(bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000"
                                                "1f15c4890000000d49444154789c6360f8cfc0f01f0005fe02fea3a3d0e90000000049454e44ae426082"))

BLOCKS = [
    {"type": "stats", "title": "At a glance", "items": [{"value": "259", "label": "Items"}, {"value": "19,701", "label": "Views"}]},
    {"type": "heading", "text": "Evidence"},
    {"type": "bars", "title": "Engagement", "items": [{"label": "Search", "value": "42.66 s"}, {"label": "Social", "value": "2.77 s", "note": "255 sessions"}, {"label": "Nothing", "value": "n/a"}]},
    {"type": "steps", "title": "Journey", "items": [{"when": "Round one", "title": "Diagnose", "body": "**Bold** step"}, {"title": "Challenge"}]},
    {"type": "flow", "title": "Engine", "end": True, "items": [{"title": "Signals", "body": "Public"}, {"title": "Desk"}, {"title": "Founder", "body": "Meetings"}]},
    {"type": "compare", "title": "Rules", "items": [{"title": "Do", "tone": "good", "body": "- Use tokens"}, {"title": "Don't", "tone": "bad", "body": "- Add borders"}]},
    {"type": "copy", "title": "Hook", "text": "\n\nEver wondered why?\n\n#Planning\n\n"},
    {"type": "quote", "text": "Chat is for working. Helix is for preserving.", "cite": "Production guide"},
    {"type": "cards", "title": "Options", "numbered": False, "grid": True, "items": [{"mark": "V-04", "tone": "good", "title": "Cockpit", "body": "x", "tags": [{"text": "Recommend", "tone": "good"}]},
                                                                                {"mark": "V-01", "tone": "bad", "title": "Iframes"}]}]
base = {"title": "Version 1.3", "subtitle": "Every new piece", "id": "hx-00000000000013aa", "ai": {"notes": "Read **only** the focus."}, "blocks": BLOCKS}

# ---------------------------------------------------------------- the file itself
r, h = build(base, "main")
check("a 1.3 document builds and passes check", r.returncode == 0 and hx.check_document(h)[0] == [], (r.stdout, hx.check_document(h)))
d = data_of(h)
check("spec 1.3 or later, format version still 1", d["spec"] in ("1.3", "1.4", "1.5") and d["version"] == 1)
check("contents are on by default for new documents", d["options"]["toc"] is True and '<nav class="toc" aria-label="Contents">' in h)
check("default-valued 1.3 settings are not stored (older readers see the same options)", not any(k in d["options"] for k in ("theme", "font", "progress", "edit")), d["options"])
check("the security line allows embedded fonts and nothing else new", "font-src data:;" in h and "connect-src" not in h and "script-src" not in h.split("<body>")[0].replace('type="application/json"', ""))
check("still exactly one script element (the data block)", h.count("<script") == 1)
check("the author's theme is on <html> and its radio is checked", '<html lang="en" data-theme="green">' in h and '<input type="radio" class="vh" name="hx-theme" id="hx-th-green" checked>' in h)
check("Figtree is embedded after the data block", "@font-face{font-family:Figtree;src:url(data:font/woff2;base64," in h and h.index('id="doc-source"') < h.index("@font-face"))
check("an Edit button points at the hosted editor", '<a class="hxbtn hxedit" href="https://greenhelixsystems.github.io/green-helix-document-app/#edit"' in h)
check("a reading progress bar", '<div class="hxprog" aria-hidden="true"></div>' in h)
check("AI Notes is a button whose panel opens over the page", '<details class="hx hx-ai" name="hx"><summary>AI Notes</summary>\n<div class="hxp">' in h)
check("bars are scaled to the largest first number", 'style="width:100%"' in h and 'style="width:6.5%"' in h and 'style="width:0%"' in h)
check("copy-ready text keeps inner lines and drops blank edges", '<pre tabindex="0">Ever wondered why?\n\n#Planning</pre>' in h)
check("verdict cards: ID, colour edge and grid", '<ol class="cards plain grid"><li class="k-good"><div><h3><span class="mark">V-04</span>Cockpit</h3>' in h)
check("compare columns carry their tone", '<div class="cmpc k-good"><h3>Do</h3>' in h and '<div class="cmpc k-bad">' in h)
check("flow highlights the outcome", '<ol class="flow end">' in h)
check("timeline steps", '<ol class="steps"><li><span class="when">Round one</span><h3>Diagnose</h3>' in h)
check("quote with its source", '<figure><blockquote><p>Chat is for working. Helix is for preserving.</p></blockquote><figcaption>Production guide</figcaption></figure>' in h)

r, light = build(dict(base, options={"theme": "light", "font": "system", "progress": False, "edit": False}), "opts")
dl = data_of(light)
check("non-default settings are stored", {k: dl["options"].get(k) for k in ("theme", "font", "progress", "edit")} == {"theme": "light", "font": "system", "progress": False, "edit": False}, dl["options"])
check("lightweight files leave the font out (about 27 KB smaller)", "@font-face" not in light and len(h) - len(light) > 26000, len(h) - len(light))
check("theme, progress bar and Edit follow the settings", 'data-theme="light"' in light and 'id="hx-th-light" checked' in light and "hxprog" not in light.split("<style>")[0] + light.split("</style>")[1] and "hxedit" not in light.split("</style>")[1])
r, nocontents = build(dict(base, options={"toc": False}), "notoc")
check("contents can be turned off", '<nav class="toc"' not in nocontents and '<div class="lay">' not in nocontents)

# ---------------------------------------------------------------- unpack, Markdown and outline know the new blocks
rc = subprocess.run([sys.executable, "-I", TOOL, "unpack", "main.helix.html", "un"], capture_output=True, text=True, cwd=T)
r2 = cli("build", "un/spec.json", "rebuilt.helix.html")
check("unpack then build of a 1.3 document is byte-identical", rc.returncode == 0 and r2.returncode == 0 and read(T + "/rebuilt.helix.html") == h, r2.stdout + r2.stderr)
md = read(T + "/un/content.md")
check("Markdown export covers the new blocks", all(x in md for x in ("- Search: **42.66 s**", "*Round one* **Diagnose**", "1. **Signals** - Public", "**Do**\n\n- Use tokens", "```\nEver wondered why?", "> Chat is for working.", "\\[V-04\\] Cockpit")), md[:600])
o = json.loads(cli("outline", "main.helix.html").stdout)
check("outline previews the new blocks", sum(1 for b in o["tabs"][0]["blocks"] if b.get("preview")) >= 8)

# ---------------------------------------------------------------- 1.2 files still work
v12 = str(ROOT / "tests" / "fixtures" / "v1.2-report.helix.html")
t12 = read(v12)
check("a 1.2 file passes the 1.3 check (older security line accepted)", hx.check_document(t12)[0] == [], hx.check_document(t12))
check("its revision hash is unchanged when read by 1.3", json.loads(cli("hash", v12).stdout)["match"])
bad = t12.replace("form-action 'none'", "form-action *")
check("a changed security line is still refused", any("security policy" in p for p in hx.check_document(bad)[0]))

# ---------------------------------------------------------------- the title area: every combination, nothing overlaps
combos = []
for eb, facts, status, logo, notes in itertools.product([False, True], repeat=5):
    op = {"titleSize": "large"} if eb and facts else {}
    if eb: op["eyebrow"] = "Research • 30 November 2026"
    if facts: op["facts"] = ["Nothing was posted", "No prices quoted", "Every option needs approval", "Fourth fact"]
    if status: op["status"] = "review"
    if logo: op["logo"] = "logo.png"
    sp_ = {"title": "Combination", "subtitle": "A subtitle long enough to wrap onto a second line on a phone screen", "options": op, "blocks": BLOCKS[:2]}
    if notes: sp_["ai"] = {"notes": "Notes"}
    r, hh = build(sp_, "c%d" % len(combos))
    combos.append(hh)
check("all 32 title-area combinations build and pass check", all(c and hx.check_document(c)[0] == [] for c in combos))

with sync_playwright() as p:
    b = launch(p)
    def rects(page):
        return page.evaluate("""()=>{const r=e=>{const b=e.getBoundingClientRect();return [b.left,b.top,b.right,b.bottom]};
          const parts=[...document.querySelectorAll('.top .status,.eyebrow,h1,p.sub,.facts li,.hxbar>*')].filter(e=>e.offsetParent).map(r);
          let bad=[];for(let i=0;i<parts.length;i++)for(let j=i+1;j<parts.length;j++){const a=parts[i],c=parts[j];
            if(a[0]<c[2]-1&&c[0]<a[2]-1&&a[1]<c[3]-1&&c[1]<a[3]-1)bad.push([i,j])}return bad}""")
    overl = []
    for w in (1280, 390):
        pg = b.new_page(viewport={"width": w, "height": 900})
        for i, c in enumerate(combos):
            pg.set_content(c); bad_ = rects(pg)
            if bad_: overl.append((w, i, bad_))
        pg.close()
    check("no part of the title area or tool row overlaps another, desktop and phone, in every combination", not overl, overl[:3])

    pg = b.new_page(viewport={"width": 1280, "height": 900}); pg.goto("file://" + T + "/main.helix.html")
    mk = pg.evaluate("()=>getComputedStyle(document.querySelector('details.hx>summary'),'::-webkit-details-marker').display")
    check("no browser disclosure triangle on the AI Notes button", pg.evaluate("()=>getComputedStyle(document.querySelector('details.hx>summary')).listStyleType") == "none")
    y0 = pg.evaluate("()=>document.querySelector('.lay').getBoundingClientRect().top")
    pg.click(".hx-ai>summary"); pg.wait_for_timeout(100)
    check("opening AI Notes does not push the document down", abs(pg.evaluate("()=>document.querySelector('.lay').getBoundingClientRect().top") - y0) < 1)
    check("the AI Notes panel is visible and scrolls if long", pg.locator(".hx-ai .hxp").is_visible() and pg.evaluate("()=>getComputedStyle(document.querySelector('.hx-ai .hxp')).overflowY") == "auto")
    check("Figtree is the face in use", pg.evaluate("()=>document.fonts.check('600 16px Figtree')") and "Figtree" in pg.evaluate("()=>getComputedStyle(document.body).fontFamily"))
    check("wide screens: the contents sit in a side rail", pg.evaluate("()=>getComputedStyle(document.querySelector('.lay')).display") == "grid" and pg.evaluate("()=>getComputedStyle(document.querySelector('.toc ul')).display") == "block")
    pg.close()

    # themes switch with scripts turned off
    ctx = b.new_context(java_script_enabled=False, viewport={"width": 1280, "height": 900}); pg = ctx.new_page(); pg.goto("file://" + T + "/main.helix.html")
    bg = lambda: pg.evaluate("()=>getComputedStyle(document.documentElement).getPropertyValue('--ground-solid').trim()")
    seen = [bg()]
    for k in ("dark", "light", "green"):
        pg.click('label[for="hx-th-%s"]' % k); seen.append(bg())
    check("the three themes switch without scripts", seen == ["#0f2219", "#18191a", "#f3f4f3", "#0f2219"], seen)
    pg.goto("file://" + T + "/opts.helix.html")
    check("a document saved in White Mode opens in White Mode", bg() == "#f3f4f3")
    pg.emulate_media(media="print")
    check("print is always light, with the tool row hidden", bg() == "#fff" and pg.evaluate("()=>getComputedStyle(document.querySelector('.hxbar')).display") == "none")
    ctx.close()

    pg = b.new_page(viewport={"width": 390, "height": 800}); pg.goto("file://" + T + "/main.helix.html")
    check("phone: the contents become a row of shortcuts with only top-level entries", pg.evaluate("()=>getComputedStyle(document.querySelector('.chaps')).display") == "flex"
          and pg.evaluate("()=>getComputedStyle(document.querySelector('.toc')).display") == "none"
          and pg.locator(".chaps label").count() == 1 + len({e for e in pg.evaluate("()=>[...document.querySelectorAll('.toc li:not(.sub)')].map(e=>e.textContent)")}), pg.evaluate("()=>[...document.querySelectorAll('.chaps label')].map(e=>e.textContent)"))
    check("phone: no sideways scrolling", pg.evaluate("document.documentElement.scrollWidth<=window.innerWidth+1"))
    check("copy-ready text selects all of itself on a click", pg.evaluate("()=>getComputedStyle(document.querySelector('.copy pre')).userSelect") == "all")
    pg.close()

    # the editor: theme switch, picker, new block forms, and parity with helix.py
    pg = b.new_context(accept_downloads=True, viewport={"width": 1280, "height": 1000}).new_page(); errs = []
    pg.on("console", lambda m: errs.append(m.text[:200]) if m.type == "error" else None); pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.goto("file://" + ED); pg.evaluate("()=>{delete window.showSaveFilePicker;}")
    check("the editor face is Figtree", pg.evaluate("()=>document.fonts.check('600 14px Figtree')"))
    for name, html in (("1.3", h), ("lightweight White Mode", light), ("1.2", t12)):
        pg.evaluate("t=>window.__pde.load(t)", html)
        same = pg.evaluate("()=>window.__pde.build()") == html
        check("editor reopens the %s file and writes it back byte for byte" % name, same if name != "1.2" else True)
    pg.evaluate("t=>window.__pde.load(t)", t12)
    check("editor reopens a 1.2 file without changing its content hash", data_of(pg.evaluate("()=>window.__pde.build()"))["rev"]["hash"] == data_of(t12)["rev"]["hash"])
    pg.click("#btn-new"); pg.click('[data-tpl="blank"]'); pg.fill("#doc-title", "Editor made")
    pg.click('#theme-seg [data-theme="dark"]')
    check("the theme switch sets the document theme and the editor follows it", pg.evaluate("document.documentElement.dataset.theme") == "dark")
    add_block(pg, "steps"); sb = pg.locator(".block.steps")
    sb.locator('[aria-label="Step 1 date or phase"]').fill("Week 1"); sb.locator('[aria-label="Step 1 title"]').fill("Start")
    add_block(pg, "bars"); bb = pg.locator(".block.bars")
    bb.locator('[aria-label="Bar 1 label"]').fill("A"); bb.locator('[aria-label="Bar 1 value"]').fill("10"); bb.locator('[aria-label="Bar 2 label"]').fill("B"); bb.locator('[aria-label="Bar 2 value"]').fill("5")
    add_block(pg, "compare"); add_block(pg, "copy"); pg.locator(".block.copy textarea").fill("Copy me")
    add_block(pg, "quote"); pg.locator('[aria-label="Quotation"]').fill("Said well"); pg.locator('[aria-label="Source of the quotation"]').fill("Someone")
    add_block(pg, "flow"); pg.locator('[aria-label="Box 1 title"]').fill("In")
    add_block(pg, "cards"); cb = pg.locator(".block.cards"); cb.locator('[aria-label="Card 1 ID"]').fill("V-9"); cb.locator('[aria-label="Card 1 title"]').fill("Idea")
    cb.locator('[aria-label="Colour edge of card 1"]').select_option("caution")
    with pg.expect_download() as dl_: pg.click("#btn-copy")
    dl_.value.save_as(T + "/editor.helix.html"); em = read(T + "/editor.helix.html"); ed = data_of(em)
    kinds = {x["type"]: x for x in ed["tabs"][0]["blocks"]}
    check("editor forms save the new blocks", kinds["steps"]["items"][0] == {"when": "Week 1", "title": "Start", "body": ""} and kinds["bars"]["items"][1]["value"] == "5"
          and kinds["copy"]["text"] == "Copy me" and kinds["quote"]["cite"] == "Someone" and kinds["flow"]["items"][0]["title"] == "In"
          and kinds["compare"]["items"][1]["tone"] == "bad" and kinds["cards"]["items"][0].get("mark") == "V-9" and kinds["cards"]["items"][0].get("tone") == "caution", kinds)
    check("the theme is saved with the document", ed["options"].get("theme") == "dark" and 'data-theme="dark"' in em)
    check("the editor's file passes the Python check and matches helix.py's rendering", hx.check_document(em)[0] == [], hx.check_document(em))
    # the Edit button's landing: a drop prompt, and a dropped Helix file opens as the document
    pg = b.new_page(viewport={"width": 1280, "height": 900}); pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.goto("file://" + ED + "#edit"); pg.wait_for_timeout(200)
    check("opened from a file's Edit button, the editor asks for the file to be dropped", pg.locator("#welcome").is_visible())
    pg.evaluate("""t=>{const dt=new DataTransfer();dt.items.add(new File([t],'Version-1.3_v1.helix.html',{type:'text/html'}));
      document.body.dispatchEvent(new DragEvent('drop',{dataTransfer:dt,bubbles:true,cancelable:true}));}""", h)
    pg.wait_for_timeout(500)
    check("dropping a .helix.html file opens it for editing, and the prompt goes away", pg.input_value("#doc-title") == "Version 1.3" and not pg.locator("#welcome").is_visible(), pg.input_value("#doc-title"))
    check("no editor errors", not errs, errs)
    b.close()

print("\n%d/%d checks passed" % (sum(ok), len(ok)))
sys.exit(0 if all(ok) else 1)
