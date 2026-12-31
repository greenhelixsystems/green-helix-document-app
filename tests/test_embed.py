"""Embedded mode: the editor inside a sandboxed frame, driven by the Green Helix Dashboard's postMessage protocol."""
import importlib.util, json, os, re, sys
from playwright.sync_api import sync_playwright
from common import *

T = work("embed")
ok = []
def check(name, cond, extra=""):
    ok.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name + ((" | " + str(extra)[:300]) if extra != "" else ""))
sp = importlib.util.spec_from_file_location("helix", TOOL); hx = importlib.util.module_from_spec(sp); sp.loader.exec_module(hx)
data_of = lambda h: json.loads(re.search(r'id="doc-source">(.*?)</script>', h, re.S).group(1))

spec = {"title": "Embedded", "subtitle": "In the Dashboard", "id": "hx-0000000000embed", "blocks": [
    {"type": "stats", "title": "At a glance", "items": [{"value": "3", "label": "Things"}]},
    {"type": "heading", "text": "Detail"}, {"type": "markdown", "title": "Notes", "md": "Some **notes**."},
    {"type": "bars", "title": "Bars", "items": [{"label": "A", "value": "10"}, {"label": "B", "value": "5"}]},
    {"type": "images", "title": "Picture", "items": ["small.jpg"]}]}
import shutil; shutil.copy(os.path.join(INPUTS, "small.jpg"), T)
json.dump(spec, open(T + "/spec.json", "w"))
import subprocess
subprocess.run([sys.executable, "-I", TOOL, "build", "spec.json", "doc.helix.html", "--now", "2026-11-30T12:00:00Z"], cwd=T, check=True, capture_output=True)
html = open(T + "/doc.helix.html", encoding="utf-8").read(); data = data_of(html)
media = {}
for aid in data["assets"]:
    m = re.search(r'id="asset-%s"[^>]*?(?:src|href)="data:[^;]+;base64,([^"]+)"' % aid, html)
    media[aid] = m.group(1)
bundle = {"document": data, "media": media}

harness = """<!doctype html><meta charset="utf-8"><body><iframe id="f" sandbox="allow-scripts" style="width:1100px;height:900px" src="file://%s"></iframe>
<script>window.got=[];window.addEventListener('message',e=>{if(e.data&&e.data.bridge==='green-helix-editor')window.got.push(e.data);});
window.send=(type,v)=>document.getElementById('f').contentWindow.postMessage(Object.assign({bridge:'green-helix-dashboard',channel:'c1',type},v||{}),'*');</script>""" % ED
open(T + "/harness.html", "w").write(harness)

with sync_playwright() as p:
    b = launch(p)
    page = b.new_page(viewport={"width": 1200, "height": 1000}); errs = []
    page.on("pageerror", lambda e: errs.append(str(e)[:200]))
    page.goto("file://" + T + "/harness.html"); page.wait_for_timeout(800)
    got = lambda t: [m for m in page.evaluate("window.got") if m["type"] == t]
    fr = [f for f in page.frames if f != page.main_frame][0]
    check("the framed editor says it is ready", len(got("ready")) == 1)
    check("before any Dashboard message it is the ordinary editor", fr.evaluate("!document.documentElement.classList.contains('embed') && !!document.getElementById('btn-save')"))
    page.evaluate("send('theme',{theme:'light',colors:{}})"); page.wait_for_timeout(100)
    check("a theme message switches to embedded mode and the Dashboard's theme", fr.evaluate("document.documentElement.classList.contains('embed') && document.documentElement.dataset.theme") == "light")
    check("standalone controls are gone (Open, New, Save, Download, Preview button)", fr.evaluate("['btn-open','btn-new','btn-save','btn-copy'].every(id=>!document.getElementById(id)) && document.getElementById('btn-preview').hidden"))
    page.evaluate("b=>send('load',{bundle:b,preview:true})", bundle); page.wait_for_timeout(600)
    check("load replies loaded and reports a height", len(got("loaded")) == 1 and got("height") and got("height")[-1]["height"] > 300, got("height")[-1:] )
    check("replies carry the Dashboard's channel", all(m.get("channel") == "c1" for m in page.evaluate("window.got") if m["type"] != "ready"))
    sh = fr.evaluate("(()=>{const r=document.getElementById('embedded-preview').shadowRoot;return {stats:!!r.querySelector('.stats'),bars:r.querySelector('.bt i')?.getAttribute('style'),img:!!r.querySelector('img[src^=\"data:image/\"]'),theme:document.getElementById('embedded-preview').dataset.theme,thsw:!!r.querySelector('.thsw'),bg:getComputedStyle(r.querySelector('main')).color}})()")
    check("preview: the 1.4 page is drawn inside the frame, in the Dashboard's theme", sh["stats"] and sh["bars"] == "width:100%" and sh["img"] and sh["theme"] == "light" and not sh["thsw"], sh)
    page.evaluate("send('preview',{value:false})"); page.wait_for_timeout(200)
    fr.fill("#doc-title", "Embedded (edited)"); page.wait_for_timeout(200)
    check("editing reports modified", got("modified") and got("modified")[-1]["dirty"] is True)
    check("the revision line says what the next save will be", "next save: v1.1" in fr.inner_text("#log-sum"), fr.inner_text("#log-sum"))
    page.evaluate("send('save')"); page.wait_for_timeout(300)
    s = got("save")
    saved = s[-1]["html"] if s else ""
    check("save sends the whole 1.5 file to the Dashboard", saved and data_of(saved)["title"] == "Embedded (edited)" and data_of(saved)["spec"] == "1.5" and hx.check_document(saved)[0] == [], hx.check_document(saved) if saved else "")
    nh = data_of(saved)["rev"]["hash"]
    page.evaluate("h=>send('saved',{revision:{n:2,label:'1.1',hash:h,parent:'%s'},log:[{rev:2,label:'1.1',at:'2026-11-30T12:01:00Z',by:'Dashboard',kind:'human',summary:'Edited'}],modified:'2026-11-30T12:01:00Z'})" % data["rev"]["hash"], nh)
    page.wait_for_timeout(200)
    check("after the Dashboard confirms the save the editor is clean on v1.1", got("modified")[-1]["dirty"] is False and "v1.1" in fr.inner_text("#log-sum"), fr.inner_text("#log-sum"))
    page.evaluate("b=>send('render',{bundle:b,requestId:7})", bundle); page.wait_for_timeout(300)
    r = got("rendered")
    check("render turns a bundle into a file without changing what is open", r and r[-1]["requestId"] == 7 and data_of(r[-1]["html"])["title"] == "Embedded" and fr.input_value("#doc-title") == "Embedded (edited)")
    check("a render of an unchanged bundle is identical to helix.py's file", r and r[-1]["html"] == html)
    page.evaluate("send('theme',{theme:'dark'})"); page.wait_for_timeout(100)
    check("theme changes follow the Dashboard", fr.evaluate("document.documentElement.dataset.theme") == "dark")
    page.evaluate("window.got=[]; document.getElementById('f').contentWindow.postMessage({bridge:'green-helix-dashboard',channel:'other',type:'save'},'*')"); page.wait_for_timeout(200)
    check("messages on another channel are ignored", page.evaluate("window.got.length") == 0)
    deck = open(str(ROOT / "examples" / "presentation" / "Spring-Season-Plan_v1.helix.html"), encoding="utf-8").read(); dd = data_of(deck); dm = {}
    for aid in dd["assets"]:
        dm[aid] = re.search(r'id="asset-%s"[^>]*?(?:src|href)="data:[^;]+;base64,([^"]+)"' % aid, deck).group(1)
    page.evaluate("b=>send('load',{bundle:b,preview:true})", {"document": dd, "media": dm}); page.wait_for_timeout(600)
    sv = fr.evaluate("(()=>{const r=document.getElementById('embedded-preview').shadowRoot,v=s=>{const e=r.querySelector(s);return !!e&&getComputedStyle(e).display!=='none'&&e.getClientRects().length>0};return {slides:r.querySelectorAll('.sl').length,controls:v('.sc'),head:v('.sh h2'),sheight:r.querySelector('.sl')?r.querySelector('#slide-2').getBoundingClientRect().height:0}})()")
    check("preview of a deck shows the slides as a readable document, without slide controls", sv["slides"] == 10 and not sv["controls"] and sv["head"] and sv["sheight"] < 800, sv)
    # 1.5.1: tabs, chapters and links to another tab work inside the preview
    json.dump({"title": "Tabbed", "tabs": [{"id": "atab%04d" % t, "title": "Tab %d" % t, "blocks": sum(([{"id": "a%d%05dhead" % (t, k), "type": "heading", "text": "Part %d.%d" % (t, k)}, {"type": "markdown", "md": "Text. [Other tab](#t-atab0001)"}] for k in range(3)), [])} for t in range(2)]}, open(T + "/tabs.json", "w"))
    subprocess.run([sys.executable, "-I", TOOL, "build", "tabs.json", "tabs.helix.html"], cwd=T, check=True, capture_output=True)
    page.evaluate("b=>send('load',{bundle:b,preview:true})", {"document": data_of(open(T + "/tabs.helix.html", encoding="utf-8").read()), "media": {}}); page.wait_for_timeout(600)
    see = "(()=>{const r=document.getElementById('embedded-preview').shadowRoot;return [...r.querySelectorAll('.panel,.ch')].filter(e=>e.getClientRects().length).map(e=>e.id||e.querySelector('h2').textContent)})()"
    tap = "s=>document.getElementById('embedded-preview').shadowRoot.querySelector(s).click()"
    fr.evaluate(tap, ".tabbar label:nth-of-type(2)"); a1 = fr.evaluate(see)
    fr.evaluate(tap, "#t-atab0001 .chaps label:nth-of-type(3)"); a2 = fr.evaluate(see)
    fr.evaluate(tap, ".tabbar label:nth-of-type(1)"); fr.evaluate(tap, "#t-atab0000 label.xl"); a3 = fr.evaluate(see)
    page.evaluate("send('preview',{value:false})"); page.wait_for_timeout(200)
    fr.locator("#btn-more").click(); opened = fr.evaluate("!document.getElementById('picker').hidden"); page.keyboard.press("Escape")
    check("embedded: Esc closes the block picker", opened and fr.evaluate("document.getElementById('picker').hidden"))
    check("preview: tabs, chapters and links to another tab work", a1 == ["t-atab0001", "Part 1.0", "Part 1.1", "Part 1.2"] and a2 == a3 == ["t-atab0001", "Part 1.1"], (a1, a2, a3))
    page.evaluate("b=>send('render',{bundle:b,requestId:8})", {"document": dd, "media": dm}); page.wait_for_timeout(400)
    check("render of a deck is identical to helix.py's file", got("rendered")[-1]["html"] == deck)
    check("no errors in the frame or the page", not errs and not got("error"), errs)
    b.close()
print("\n%d/%d checks passed" % (sum(ok), len(ok)))
sys.exit(0 if all(ok) else 1)
