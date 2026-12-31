"""1.6.1: scrolling does not wait for the page, changing view keeps the place, and editing inside a host's frame."""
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


blocks = lambda n: [b for k in range(1, n + 1) for b in ({"type": "heading", "text": "Part %d" % k}, {"type": "markdown", "title": "Text %d" % k, "md": "Some words. " * 40},
                    {"type": "table", "title": "Table %d" % k, "rows": [["A", "B"], ["1", "2"], ["3", "4"]]})]
html, problems = hx.build_from_spec({"title": "Places", "options": {"toc": True}, "tabs": [{"title": "One", "blocks": blocks(8)}, {"title": "Two", "blocks": blocks(8)}]}, T, shrink=False)
check("the test document builds", not problems, problems)
data = json.loads(re.search(r'id="doc-source">(.*?)</script>', html, re.S).group(1))
check("no fixed background image is left in the page's styles", "background-attachment" not in hx.DOC_CSS + hx.SLIDE_CSS + hx.CHART_CSS)

with sync_playwright() as p:
    b = launch(p, view="page"); errs = []
    # ---- the finished page
    for w in (1360, 900, 390):
        pg = b.new_page(viewport={"width": w, "height": 800}); pg.set_content(html); pg.wait_for_timeout(100)
        fixed = pg.evaluate("[...document.querySelectorAll('*')].filter(e=>['','::before','::after'].some(q=>getComputedStyle(e,q||null).backgroundAttachment.includes('fixed'))).map(e=>e.className)")
        pg.evaluate("scrollTo(0,900)"); pg.wait_for_timeout(80)
        row = pg.evaluate("(()=>{const t=document.querySelector('.tabbar'),r=t.getBoundingClientRect(),s=getComputedStyle(t,'::before'),l=getComputedStyle(t,'::after');return [Math.round(r.top),s.position,s.backgroundImage!=='none'||s.backgroundColor!=='rgba(0, 0, 0, 0)',l.height,document.documentElement.scrollWidth<=innerWidth,document.elementFromPoint(r.left+r.width-6,r.top+20).closest('.tabbar')===t]})()")
        check("%d px: the tab row stays on top, covers the text and needs no fixed background" % w, fixed == [] and row == [0, "fixed", True, "1px", True, True], (fixed, row)); pg.close()

    # ---- the editor by itself: the place is kept
    pg = b.new_page(viewport={"width": 1360, "height": 900}); pg.on("pageerror", lambda e: errs.append(str(e))); pg.goto("file://" + ED); pg.wait_for_timeout(200)
    pg.evaluate("t=>window.__pde.load(t)", html); pg.wait_for_timeout(200)
    IDS = [x["id"] for x in data["tabs"][0]["blocks"]]
    first = """(()=>{const page=document.body.classList.contains('pg-page'),top=document.querySelector('.bar').getBoundingClientRect().bottom;
      const l=page?[...document.getElementById('pgc').shadowRoot.querySelectorAll('.pgb')].filter(e=>e.__id!=='@top'):[...document.querySelectorAll('#blocks>[data-id]')];
      const e=l.find(e=>e.getBoundingClientRect().bottom>top+40);return page?e.__id:e.dataset.id})()"""
    pg.evaluate("document.getElementById('pgs').scrollTop=1800"); pg.wait_for_timeout(100); a = pg.evaluate(first); pg.click('#view-seg [data-view="blocks"]'); pg.wait_for_timeout(200); c = pg.evaluate(first)
    check("Page to Blocks: the first block in sight is the same", a == c and IDS.index(a) > 3, (a, c))
    pg.evaluate("scrollBy(0,2600)"); pg.wait_for_timeout(100); a = pg.evaluate(first); pg.click('#view-seg [data-view="page"]'); pg.wait_for_timeout(200); c = pg.evaluate(first)
    check("Blocks to Page: the same", a == c and IDS.index(a) > 6, (a, c))
    pg.click('#view-seg [data-view="blocks"]'); t = IDS[13]; pg.locator('[data-id="%s"] input' % t).first.click(); pg.click('#view-seg [data-view="page"]'); pg.wait_for_timeout(200)
    check("the block you were typing in is the one selected on the page", pg.evaluate("[...document.getElementById('pgc').shadowRoot.querySelectorAll('.pgsel')].map(e=>e.__id).join()") == t)
    check("the side panel stays in the editor itself", pg.locator("#pgside").is_visible() and "Edit in Blocks" not in pg.inner_text("#pgbar"))
    pg.evaluate("document.getElementById('pgs').scrollTop=0"); pg.keyboard.press("Escape"); pg.close()

    # ---- inside a host's frame
    hp = b.new_page(viewport={"width": 1000, "height": 860}); hp.on("pageerror", lambda e: errs.append("frame " + str(e)))
    host = T + "/host.html"; open(host, "w", encoding="utf-8").write('<!doctype html><iframe id="f" sandbox="allow-scripts" style="width:900px;height:760px;border:0" src="' + Path(ED).as_uri() + '"></iframe><script>window.got=[];addEventListener("message",e=>got.push(e.data));window.send=(type,v)=>f.contentWindow.postMessage(Object.assign({bridge:"green-helix-dashboard",channel:"c1",type},v||{}),"*")</script>')
    hp.goto(Path(host).as_uri()); hp.wait_for_timeout(700); fr = hp.query_selector("#f").content_frame(); got = lambda t: [m for m in hp.evaluate("got") if m["type"] == t]
    hp.evaluate("send('theme',{theme:'light'})"); hp.evaluate("d=>send('load',{bundle:{document:d,media:{}},preview:false})", data); hp.wait_for_timeout(400); n = len(got("height"))
    hp.evaluate("send('view',{value:'page',scroll:'frame'})"); hp.wait_for_timeout(300)
    check("a frame has no side panel and no Panel button: the page takes the whole width", not fr.locator("#pgside").is_visible() and not fr.locator("#pgpanel").is_visible() and fr.evaluate("document.getElementById('pgs').clientWidth>860"))
    fr.evaluate("document.getElementById('pgs').scrollTop=1500"); hp.wait_for_timeout(100); a = fr.evaluate(first); hp.evaluate("send('view',{value:'blocks',scroll:'frame'})"); hp.wait_for_timeout(300)
    check("scroll: 'frame' makes Blocks view scroll inside the frame, at the same place, with no height sent", fr.evaluate(first) == a and fr.evaluate("scrollY>300&&getComputedStyle(document.querySelector('.bar')).position==='sticky'&&Math.round(document.querySelector('.bar').getBoundingClientRect().top)===0") and len(got("height")) == n, (a, fr.evaluate(first), len(got("height")), n))
    check("a change the host asked for is not reported back", got("view") == [], got("view"))
    hp.evaluate("send('view',{value:'page',scroll:'frame'})"); hp.wait_for_timeout(300)
    fr.locator("#pgc table td").nth(3).click(); hp.wait_for_timeout(200); sel = fr.evaluate("[...document.getElementById('pgc').shadowRoot.querySelectorAll('.pgsel')].map(e=>e.__id).join()"); fr.click("#pgbar button:has-text('Edit in Blocks')"); hp.wait_for_timeout(300)
    check("Edit in Blocks opens that block and tells the host", [m["value"] for m in got("view")] == ["blocks"] and fr.evaluate(first) == sel and fr.evaluate("document.querySelectorAll('.block.here').length") == 1, (got("view"), sel, fr.evaluate(first)))
    hp.evaluate("send('view',{value:'blocks',scroll:'frame'})"); hp.wait_for_timeout(150); check("the host's answer changes nothing", len(got("view")) == 1 and fr.evaluate(first) == sel)
    fr.evaluate("document.querySelectorAll('#tabstrip button')[1].click()"); hp.wait_for_timeout(200); fr.evaluate("scrollTo(0,1400)"); hp.wait_for_timeout(100); y = fr.evaluate("scrollY")
    hp.evaluate("d=>send('load',{bundle:{document:d,media:{}},preview:false})", dict(data, rev=dict(data["rev"], n=2, label="1.1"))); hp.wait_for_timeout(400)
    check("loading the saved revision stays at the same tab and place", y > 1000 and fr.evaluate("scrollY") == y and "Part" in fr.evaluate("document.querySelector('#blocks [data-id] input').value") and fr.evaluate("document.querySelector('#blocks>[data-id]').dataset.id") == data["tabs"][1]["blocks"][0]["id"], (y, fr.evaluate("scrollY")))
    hp.evaluate("d=>send('load',{bundle:{document:d,media:{}},preview:false})", dict(data, id="another-document")); hp.wait_for_timeout(400)
    check("another document starts at its beginning", fr.evaluate("document.querySelector('#blocks>[data-id]').dataset.id") == IDS[0], fr.evaluate("document.querySelector('#blocks>[data-id]').dataset.id"))
    hp.evaluate("send('view',{value:'blocks'})"); hp.wait_for_timeout(400); check("without scroll the host sizes the frame, as before", len(got("height")) > n and got("height")[-1]["height"] > 3000)
    hp.evaluate("send('view',{value:'page',scroll:'frame'})"); hp.evaluate("send('preview',{value:true})"); hp.wait_for_timeout(400); check("the preview still sends its height", got("height")[-1]["height"] > 2000 and fr.evaluate("document.body.classList.contains('previewing')"), got("height")[-2:])
    check("no page errors", errs == [], errs)
    b.close()

print("\n%d/%d checks passed" % (sum(ok), len(ok)))
sys.exit(0 if all(ok) else 1)
