"""1.6: charts in the file, item-level patches, the short outline, copies for Helix 1.4, and Page view in the Dashboard's frame."""
from common import *
import json, re, subprocess, sys, tempfile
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
tool = lambda *a: subprocess.run([sys.executable, TOOL] + list(a), capture_output=True, text=True, cwd=T)


def make(name, spec):
    h, pr = hx.build_from_spec(spec, os.path.join(FIX, "inputs"))
    assert not pr, pr
    open(os.path.join(T, name), "w", encoding="utf-8", newline="").write(h)
    return h


chart = lambda **k: dict({"type": "chart", "title": "C"}, **k)
draw = lambda b: hx._chart_html(hx.read_document(hx.build_from_spec({"title": "x", "tabs": [{"blocks": [b]}]}, T)[0])[0]["tabs"][0]["blocks"][0])
ticks = lambda h: re.findall(r'<span style="bottom:[\d.]+%">([^<]*)</span>', h)
# ---- charts
R = [["Month", "Sales", "Costs"], ["Jan", "$1,200", "$800"], ["Feb", "$2,400", "$950"], ["Mar", "$1,900", ""]]
h = make("chart.helix.html", {"title": "Charts", "tabs": [{"blocks": [chart(kind="line", rows=R, note="Source: us", target={"value": "$2,000", "label": "Goal"}, values=True)]}]})
c = data_of(h)["tabs"][0]["blocks"][0]
check("a chart keeps its fields in this order", list(c) == ["id", "type", "title", "half", "kind", "rows", "values", "target", "note"], list(c))
check("a file with a chart says spec 1.6 and carries the chart styles; one without says 1.5 and does not", data_of(h)["spec"] == "1.6" and hx.CHART_CSS in h
      and data_of(make("plain.helix.html", {"title": "P", "tabs": [{"blocks": [{"type": "markdown", "md": "x"}]}]}))["spec"] == "1.5" and hx.CHART_CSS not in read(T + "/plain.helix.html"))
check("no script and no outside reference in a chart file", h.count("<script") == 1 and hx.check_document(h) == ([], []), hx.check_document(h))
check("axis: clean steps with the numbers' own $ sign", ticks(draw(chart(rows=R))) == ["$0", "$1,000", "$2,000", "$3,000"], ticks(draw(chart(rows=R))))
one = lambda vals, **k: draw(chart(rows=[["", "S"]] + [["r%d" % i, v] for i, v in enumerate(vals)], **k))
check("axis: large numbers are short, zero has no unit", ticks(one(["$42,000", "$324,000"])) == ["$0", "$100K", "$200K", "$300K", "$400K"], ticks(one(["$42,000", "$324,000"])))
check("numbers: K, M, brackets and minus signs are understood", [hx._ct_num(x) for x in ("$12K", "1.5M", "($800)", "-$450", "\u22127", "n/a", "", "42%", "1,234.5")] == [12000, 1.5e6, -800, -450, -7, None, None, 42, 1234.5])
check("negative columns hang from zero", '<i class="n" style="bottom:0%;height:' in one(["100", "-50"]) and "\u221250" in ticks(one(["100", "-50"])), ticks(one(["100", "-50"])))
check("a line may start above zero, columns never do", ticks(one(["101", "104"], kind="line"))[0] != "0" and ticks(one(["101", "104"]))[0] == "0")
check("an empty cell leaves a gap in a line", one(["1", "2", "", "4", "5"], kind="line").count("M") == 2)
check("the note, the target and the Data button with the raw numbers are in the page", '<p class="cnote">Source: us</p>' in h and "Goal $2,000" in h and '<details class="cdata"><summary>Data</summary>' in h and h.count("$1,200</td>") == 1)
check("a donut shows up to six parts: five and the rest together", one([str(x) for x in range(9, 0, -1)], kind="donut").count("<circle") == 6 and "Other (4)" in one([str(x) for x in range(9, 0, -1)], kind="donut"))
check("text in a chart is made safe", "<img" not in one(["1"], kind="line").replace("S", "") and "&lt;img&gt;" in draw(chart(rows=[["", "<img>"], ["<b>", "1"]])))
check("a chart without numbers shows its title only", "<figure" not in hx.build_from_spec({"title": "x", "tabs": [{"blocks": [chart(rows=[["a", "b"], ["c", "d"]])]}]}, T)[0].split("<main>")[1])
md = hx.doc_to_markdown(*(lambda d: (d[0], d[1], {}))(hx.read_document(h)))
check("Markdown export gives the numbers as a table", "*Line chart of these numbers (Goal $2,000):*" in md and "| Jan | $1,200 | $800 |" in md, md[-400:])
r = tool("unpack", "chart.helix.html", "un"); again = hx.build_from_spec(json.load(open(T + "/un/spec.json")), T + "/un")[0]
check("unpack and build give the same chart back", data_of(again)["tabs"] == data_of(h)["tabs"])

# ---- item patches
spec = {"title": "Items", "tabs": [{"id": "atab00001", "blocks": [
    {"id": "abars00001", "type": "bars", "title": "B", "items": [{"label": "Rent", "value": "100"}, {"label": "Food", "value": "60"}, {"label": "Fun", "value": "10", "tone": "bad"}]},
    {"id": "atabl00001", "type": "table", "title": "T", "rows": [["Item", "Cost"], ["Rent", "100"], ["Food", "60"]]},
    {"id": "achar00001", "type": "chart", "title": "Ch", "rows": [["Month", "2025", "2026"], ["Jan", "1", "2"], ["Feb", "3", "4"]]},
    {"id": "amark00001", "type": "markdown", "title": "M", "md": "The plan is good. The budget is $100."},
    {"id": "afile00001", "type": "files", "title": "F", "items": [{"file": "small-report.pdf"}]},
    {"id": "acheck0001", "type": "checklist", "title": "L", "items": [{"text": "One"}, {"text": "Two"}]}]}]}
make("items.helix.html", spec)
base = data_of(read(T + "/items.helix.html"))["rev"]["hash"]


def patch(*ops, **k):
    json.dump(dict({"base": base, "ops": list(ops)}, **k), open(T + "/p.json", "w"))
    r = tool("patch", "items.helix.html", "p.json", "-o", "o.helix.html")
    if r.returncode:
        return r.stdout
    return {b["id"]: b for t in data_of(read(T + "/o.helix.html"))["tabs"] for b in t["blocks"]}


o = patch({"op": "set_item", "id": "abars00001", "match": {"label": "Food"}, "fields": {"value": "75", "tone": "good"}}, {"op": "set_item", "id": "abars00001", "item": 3, "fields": {"tone": None}},
          {"op": "insert_item", "id": "abars00001", "at": 2, "value": {"label": "Heat", "value": "30"}}, {"op": "move_item", "id": "abars00001", "item": 1, "to": 4})
check("set, insert and move items by number or by what they say", [(i["label"], i["value"], i.get("tone")) for i in o["abars00001"]["items"]] == [("Heat", "30", None), ("Food", "75", "good"), ("Fun", "10", None), ("Rent", "100", None)], o)
o = patch({"op": "set_item", "id": "atabl00001", "match": {"Item": "Food"}, "fields": {"Cost": 80}}, {"op": "insert_item", "id": "atabl00001", "value": {"Item": "Heat", "Cost": "30"}}, {"op": "delete_item", "id": "atabl00001", "item": 2},
          {"op": "insert_item", "id": "achar00001", "value": ["Mar", 5, 6]}, {"op": "set_item", "id": "achar00001", "item": 2, "fields": {"2026": "9"}})
check("tables and charts: rows and cells, by heading or number", o["atabl00001"]["rows"] == [["Item", "Cost"], ["Food", "80"], ["Heat", "30"]] and o["achar00001"]["rows"][1:] == [["Jan", "1", "9"], ["Feb", "3", "4"], ["Mar", "5", "6"]], o)
o = patch({"op": "replace_text", "id": "amark00001", "find": "$100", "with": "$120"}, {"op": "set_item", "id": "afile00001", "item": 1, "fields": {"note": "Signed"}}, {"op": "set_item", "id": "acheck0001", "item": 2, "fields": {"done": True}})
check("a few words, a file's description and a tick", o["amark00001"]["md"] == "The plan is good. The budget is $120." and list(o["afile00001"]["notes"].values()) == ["Signed"] and [i["done"] for i in o["acheck0001"]["items"]] == [False, True], o)
for name, op, want in [("words that appear twice", {"op": "replace_text", "id": "amark00001", "find": "The ", "with": "A "}, "appears 2 times"), ("an item that is not there", {"op": "delete_item", "id": "abars00001", "item": 9}, "from 1 to 3"),
                       ("a match that fits nothing", {"op": "set_item", "id": "abars00001", "match": {"label": "Nope"}, "fields": {"value": "1"}}, "fits 0 items"), ("a field items do not have", {"op": "set_item", "id": "abars00001", "item": 1, "fields": {"valeu": "1"}}, "have label, value"),
                       ("deleting the heading row", {"op": "delete_item", "id": "atabl00001", "item": 1}, "heading row"), ("a column that is not there", {"op": "set_item", "id": "atabl00001", "item": 2, "fields": {"Price": "1"}}, "no single column"),
                       ("too many cells", {"op": "insert_item", "id": "atabl00001", "value": ["a", "b", "c"]}, "has 2 columns"), ("items of a text block", {"op": "delete_item", "id": "amark00001", "item": 1}, "has no items")]:
    r = patch(op); check("refused with a reason: " + name, isinstance(r, str) and "op 1: " in r and want in r, r)

# ---- outline and sections
big = {"title": "Big", "tabs": [{"id": "atabaa%03d" % t, "title": "T%d" % t, "blocks": sum(([{"id": "ahd%03d%04d" % (t, k), "type": "heading", "text": "Part %d" % k}] + [{"type": "markdown", "title": "S%d" % j, "md": "word " * 30} for j in range(3)] for k in range(10)), [])} for t in range(2)]}
make("big.helix.html", big); out = lambda *a: json.loads(tool("outline", "big.helix.html", *a).stdout)
s, one_, full = out(), out("--tab", "atabaa001"), out("--full")
check("a long document's outline lists sections", len(s["tabs"][0]["sections"]) == 10 and s["tabs"][0]["block_count"] == 40 and s["tabs"][0]["sections"][3] == {"id": "ahd0000003", "title": "Part 3", "blocks": 3, "chars": 456} and "--tab" in s["note"], s["tabs"][0]["sections"][3])
check("--tab lists every block of that tab only; --full of all", "sections" in one_["tabs"][0] and len(one_["tabs"][1]["blocks"]) == 40 and all(len(t["blocks"]) == 40 for t in full["tabs"]))
check("the short outline is under a quarter of the full one", len(tool("outline", "big.helix.html").stdout) * 4 < len(tool("outline", "big.helix.html", "--full").stdout))
check("a short document's outline is as before", "blocks" in json.loads(tool("outline", "items.helix.html").stdout)["tabs"][0])
g = json.loads(tool("get", "big.helix.html", "ahd0010002", "--section").stdout)["blocks"]
check("get --section brings a heading's whole section", [b["type"] for b in g] == ["heading", "markdown", "markdown", "markdown"] and g[1]["title"] == "S0")

# ---- a copy for 1.4
SP = {"title": "Deck", "subtitle": "Sub", "options": {"view": "present"}, "tabs": [{"blocks": [
    {"type": "markdown", "title": "Before", "md": "Intro"}, {"type": "slide", "layout": "title", "title": "Deck", "subtitle": "Sub", "notes": "Hello\nall"}, {"type": "slide", "title": "Costs & <more>", "label": "Part 1", "subtitle": "Why", "foot": "Source: us"},
    {"type": "bars", "items": [{"label": "a", "value": "2", "tone": "good"}, {"label": "b", "value": "1"}]}, {"type": "slide", "label": "Only a label"},
    chart(title="Chart", rows=R, target={"value": "$2,000"}, note="A note"), {"type": "images", "style": "logos", "items": [{"file": "small.jpg", "caption": "L"}]}]}]}
src = make("deck.helix.html", SP); r = tool("older", "deck.helix.html", "--now", "2026-12-31T12:00:00Z"); f = T + "/deck_for-Helix-1.4.helix.html"
check("older writes a separate copy and says what changed", r.returncode == 0 and r.stdout.count("CHANGED: ") == 5 and os.path.exists(f) and read(T + "/deck.helix.html") == src, r.stdout)
old = data_of(read(f)); kinds = [b["type"] for b in old["tabs"][0]["blocks"]]
check("it holds only what 1.4 knows", old["spec"] == "1.4" and kinds == ["markdown", "collapsible", "heading", "text", "bars", "text", "heading", "table", "text", "images"] and "view" not in old["options"] and "tone" not in old["tabs"][0]["blocks"][4]["items"][0] and "style" not in old["tabs"][0]["blocks"][-1], kinds)
check("it is a new document that names its original, and passes check", old["id"] != data_of(src)["id"] and old["source"] == {"system": "helix", "ref": data_of(src)["id"] + " v1"} and "3 slides became headings" in old["log"][0]["note"] and hx.check_document(read(f)) == ([], []), (old["log"], hx.check_document(read(f))))
check("a document with nothing newer needs no copy", "no copy is needed" in tool("older", "plain.helix.html").stdout)

bare = lambda d: re.sub(r'"a[0-9a-z]{6,24}"', '"ID"', json.dumps([d["title"], d["subtitle"], d["options"], d["tabs"]], sort_keys=True))
with sync_playwright() as p:
    b = launch(p); errs = []; said = []
    pg = b.new_page(accept_downloads=True); pg.on("pageerror", lambda e: errs.append(str(e)[:300])); pg.on("dialog", lambda d: (said.append(d.message), d.accept()))
    pg.goto("file://" + ED); pg.evaluate("t=>{window.__pde.load(t)}", src); pg.click("#btn-options")
    with pg.expect_download() as dl: pg.click("#btn-older")
    dl.value.save_as(T + "/ed.helix.html"); e = data_of(read(T + "/ed.helix.html"))
    check("the editor makes the same copy as helix.py", bare(e) == bare(old) and e["spec"] == "1.4" and dl.value.suggested_filename.endswith("_v1_for-Helix-1.4.helix.html") and hx.check_document(read(T + "/ed.helix.html")) == ([], []), (bare(e)[:900], bare(old)[:900]))
    check("after saying what changes, and leaves the open document alone", "3 slides became headings" in said[-1] and pg.evaluate("()=>window.__pde.build()") == src, said[-1:])
    # charts in a browser: hover box, Data button, phone, print, slides
    pg.goto("file://" + T + "/chart.helix.html"); vis = lambda s: pg.evaluate("s=>[...document.querySelectorAll(s)].some(e=>e.checkVisibility({contentVisibilityAuto:false}))", s)
    check("only the chart shows until Data is pressed", vis(".cplot") and not vis(".cdata table")); pg.click(".cdata>summary"); check("Data shows the raw numbers", vis(".cdata table") and pg.locator(".cdata tbody tr").count() == 3)
    r = pg.locator(".cb").nth(1).bounding_box(); pg.mouse.move(r["x"] + r["width"] / 2, r["y"] + 60); check("pointing at a month shows its numbers", pg.locator(".cb").nth(1).locator(".ctip").is_visible() and "$2,400" in pg.locator(".cb").nth(1).locator(".ctip").inner_text())
    pg.click(".cdata>summary"); pg.emulate_media(media="print"); check("print shows the chart without the button or the numbers", vis(".cplot") and not vis(".cdata")); pg.emulate_media(media="screen")
    pg.set_viewport_size({"width": 360, "height": 740}); check("a phone needs no sideways scrolling", pg.evaluate("document.documentElement.scrollWidth<=innerWidth+1"))
    # ---- the Dashboard's frame
    fr_html = """<!doctype html><body><iframe id="f" sandbox="allow-scripts" style="width:1200px;height:800px" src="file://%s"></iframe><script>window.got=[];addEventListener('message',e=>got.push(e.data));
      window.send=(type,v)=>document.getElementById('f').contentWindow.postMessage(Object.assign({bridge:'green-helix-dashboard',channel:'c',type},v||{}),'*')</script>""" % ED
    open(T + "/frame.html", "w").write(fr_html); pg.set_viewport_size({"width": 1300, "height": 900}); pg.goto("file://" + T + "/frame.html"); pg.wait_for_timeout(700)
    rd = [m for m in pg.evaluate("got") if m["type"] == "ready"]
    check("the framed editor says which version and views it has", rd and rd[0].get("spec") == "1.6" and rd[0].get("views") == ["blocks", "page"], rd)
    fr = pg.query_selector("#f").content_frame(); D = data_of(h)
    pg.evaluate("d=>send('load',{bundle:{document:d,media:{}},preview:true})", D); pg.wait_for_timeout(500)
    shown = fr.evaluate("(()=>{const r=document.getElementById('embedded-preview').shadowRoot;return [r.querySelectorAll('.cg path').length,r.querySelector('.cl').style.bottom,r.querySelector('.cdata').tagName,!!r.querySelector('svg').getAttribute('viewBox')]})()")
    check("the Dashboard's preview draws charts", shown == [2, "0%", "DETAILS", True], shown)
    pg.evaluate("send('preview',{value:false})"); pg.wait_for_timeout(150)
    check("in the frame it starts in Blocks view, without the view switch or Present", not fr.evaluate("document.body.classList.contains('pg-page')") and not fr.locator("#view-seg").is_visible() and not fr.locator("#btn-present").is_visible())
    n = len(pg.evaluate("got")); pg.evaluate("send('view',{value:'page'})"); pg.wait_for_timeout(300)
    check("a view message switches it to Page view, filling the frame", fr.locator("#pgc .chart").is_visible() and fr.evaluate("document.documentElement.scrollHeight<=innerHeight+1") and not [m for m in pg.evaluate("got")[n:] if m["type"] == "height"], pg.evaluate("got")[n:])
    fr.locator("#pgc section h2").click(); pg.keyboard.press("ControlOrMeta+a"); pg.keyboard.type("Typed in the frame"); pg.wait_for_timeout(100); pg.evaluate("send('save',{})"); pg.wait_for_timeout(300)
    sv = [m for m in pg.evaluate("got") if m["type"] == "save"]; check("edits there are saved through the Dashboard as before", sv and data_of(sv[-1]["html"])["tabs"][0]["blocks"][0]["title"] == "Typed in the frame" and hx.check_document(sv[-1]["html"])[0] == [], sv and hx.check_document(sv[-1]["html"]))
    check("no page errors", errs == [], errs)
    b.close()

print("\n%d/%d checks passed" % (sum(ok), len(ok)))
sys.exit(0 if all(ok) else 1)
