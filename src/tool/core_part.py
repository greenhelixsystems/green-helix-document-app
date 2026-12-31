# ---------------------------------------------------------------------------
# Rendering: a port of the editor's buildDocument.
# ---------------------------------------------------------------------------
import base64
import datetime
import hashlib
import json
import math

_MONTHS = "January February March April May June July August September October November December".split()


def _tab_name(t, i):
    return trim(t["title"]) or "Tab %d" % (i + 1)


def _is_num(s):
    s = trim(s)
    s = re.sub(r"^[-+]?\$", "", s).replace(",", "")
    return s != "" and re.fullmatch(r"[-+]?([0-9]+\.?[0-9]*|\.[0-9]+)%?", s) is not None


def _paras(text):
    return [p for p in re.split(r"\n+", text) if trim(p)]


def fingerprint(a):
    if not a.get("sha"):
        a["sha"] = hashlib.sha256(base64.b64decode(a["b64"])).hexdigest()
    return a["sha"]


def _bar_num(s):
    m = re.search(r"-?[0-9]+(?:\.[0-9]+)?", _s(s).replace(",", ""))
    return float(m.group(0)) if m else 0.0


def _copy_text(t):
    lines = _s(t).split("\n")
    while lines and not trim(lines[0]):
        lines.pop(0)
    while lines and not trim(lines[-1]):
        lines.pop()
    return "\n".join(lines)


def _md_or_empty(body):
    return '<div class="rich md">' + md_render(body) + "</div>" if trim(body) else ""


def _section(b, inner):
    return '<section id="s-' + b["id"] + '">' + ("<h2>" + esc(trim(b["title"])) + "</h2>" if trim(b["title"]) else "") + inner + "</section>"


def _known(b):
    """1.5.1: a file made with a newer version may hold block types this version does not know. They are kept exactly as they are."""
    return b["type"] in LABEL


def _title(b):
    t = b.get("text") if b["type"] == "heading" else b.get("title")
    return trim(t) if isinstance(t, str) else ""


def newer_spec(v):
    """The file's spec when it is newer than this tool's, else ''."""
    if not isinstance(v, str) or not re.fullmatch(r"[0-9]{1,4}(\.[0-9]{1,4}){0,2}", v):
        return ""
    a, c = ([int(x) for x in y.split(".")] + [0, 0] for y in (v, SPEC))
    return v if a[:3] > c[:3] else ""


def unknown_blocks(doc):
    return [b for t in doc["tabs"] for b in t["blocks"] if not _known(b)]


def _deep_strings(v, out):
    if isinstance(v, str):
        out.append(v)
    elif isinstance(v, list):
        for x in v:
            _deep_strings(x, out)
    elif isinstance(v, dict):
        for k in v:
            out.append(k)
            _deep_strings(v[k], out)
    return out


def _carried(b, doc, assets):
    """The files only this block uses: its note on the page has to carry them."""
    own = {doc["options"]["logo"]}
    for t in doc["tabs"]:
        for x in t["blocks"]:
            if x["type"] == "images":
                own.update(it["asset"] for it in x["items"])
            if x["type"] == "files":
                own.update(x["items"])
    res = []
    for x in unknown_blocks(doc):
        res = []
        for s in _deep_strings(x, []):
            if s in assets and s not in own:
                own.add(s)
                res.append(s)
        if x is b or x["id"] == b["id"]:
            break
    return sorted(res)


def _unknown_html(b, doc, assets):
    t = _title(b)
    return ('<section class="unk" id="s-' + b["id"] + '">' + ("<h2>" + esc(t) + "</h2>" if t else "") + "<p>This part was made with a newer version of Helix (block type \u201c" + esc(b["type"])
            + "\u201d). It is kept in this file, and a newer editor can show it.</p>"
            + "".join('<p><a class="dl" id="asset-' + k + '" download="' + esc(assets[k]["name"]) + '" href="data:' + assets[k]["type"] + ";base64," + assets[k]["b64"] + '">Download ' + esc(assets[k]["name"]) + "</a></p>"
                      for k in _carried(b, doc, assets)) + "</section>")


def _render_block(b, doc, assets, bare=False):
    t = b["type"]
    if not _known(b):
        return _unknown_html(b, doc, assets)
    if t == "heading":
        return '<h2 class="group" id="s-' + b["id"] + '">' + esc(trim(b["text"])) + "</h2>" if trim(b["text"]) else ""
    if t == "text":
        c = sanitize(b["html"])
        return _section(b, '<div class="rich">' + c + "</div>") if (c or trim(b["title"])) else ""
    if t == "markdown":
        c = md_render(b["md"])
        return _section(b, '<div class="rich md">' + c + "</div>") if (c or trim(b["title"])) else ""
    if t == "images":
        figs = []
        for it in b["items"]:
            a = assets.get(it["asset"])
            if not a:
                continue
            cap = trim(it["caption"])
            figs.append('<figure><details class="zoom"><summary title="Enlarge or shrink this image"><img id="asset-' + it["asset"] + '" alt="' + esc(cap or a["name"])
                        + '" src="data:' + a["type"] + ";base64," + a["b64"] + '"></summary></details>' + ("<figcaption>" + esc(cap) + "</figcaption>" if cap else "") + "</figure>")
        return _section(b, '<div class="gallery' + (" one" if len(b["items"]) == 1 else "") + (" logos" if b.get("style") == "logos" else "") + '">' + "".join(figs) + "</div>") if figs else ""
    if t == "table":
        rows = b["rows"]
        cols = len(rows[0])
        num = []
        for c in range(cols):
            any_ = False
            all_ = True
            for r in range(1, len(rows)):
                v = trim(rows[r][c] if c < len(rows[r]) else "")
                if v:
                    any_ = True
                    if not _is_num(v):
                        all_ = False
            num.append(any_ and all_)
        head = "<tr>" + "".join("<th" + (' class="num"' if num[i] else "") + ' scope="col">' + esc(x) + "</th>" for i, x in enumerate(rows[0])) + "</tr>"
        body = "".join("<tr>" + "".join("<td" + (' class="num"' if num[i] else "") + ">" + chip_html(x) + "</td>" for i, x in enumerate(row)) + "</tr>"
                       for row in rows[1:] if any(trim(x) for x in row))
        if not body:
            return ""
        t_ = '<div class="scroll"><table><thead>' + head + "</thead><tbody>" + body + "</tbody></table></div>"
        return t_ if bare else _section(b, t_)
    if t == "chart":
        c = _chart_html(b)
        tt = trim(b["title"])
        nt = trim(_s(b.get("note")))
        if not c and not tt:
            return ""
        return ('<section class="ct" id="s-' + b["id"] + '">' + ("<h2>" + esc(tt) + "</h2>" if tt else "") + c + ('<p class="cnote">' + esc(nt) + "</p>" if nt else "")
                + ('<details class="cdata"><summary>Data</summary>' + _render_block(dict(b, type="table"), doc, assets, True) + "</details>" if c else "") + "</section>")
    if t == "collapsible":
        d = "".join("<details><summary>" + esc(trim(it["summary"]) or "Details") + "</summary>" + "".join("<p>" + esc(trim(p)) + "</p>" for p in _paras(it["body"])) + "</details>"
                    for it in b["items"] if trim(it["summary"]) or trim(it["body"]))
        return _section(b, d) if (d or trim(b["title"])) else ""
    if t == "callout":
        tone = b["tone"] if b["tone"] in TONES else "note"
        ps = "".join("<p>" + esc(trim(p)) + "</p>" for p in _paras(b["text"]))
        if not ps and not trim(b["title"]):
            return ""
        return ('<section class="callout c-' + tone + '" id="s-' + b["id"] + '"><p class="ctag">' + TONES[tone] + "</p>"
                + ("<h2>" + esc(trim(b["title"])) + "</h2>" if trim(b["title"]) else "") + ps + "</section>")
    if t == "checklist":
        li = "".join("<li" + (' class="done"><span class="vh">Done: </span>' if it["done"] else ">") + esc(trim(it["text"])) + "</li>" for it in b["items"] if trim(it["text"]))
        return _section(b, '<ul class="checks">' + li + "</ul>") if (li or trim(b["title"])) else ""
    if t == "stats":
        d = "".join('<div class="stat"><b>' + esc(trim(it["value"])) + "</b>" + ("<span>" + esc(trim(it["label"])) + "</span>" if trim(it["label"]) else "")
                    + ("<small>" + esc(trim(it["note"])) + "</small>" if trim(it["note"]) else "") + "</div>" for it in b["items"] if trim(it["value"]) or trim(it["label"]))
        return _section(b, '<div class="stats">' + d + "</div>" if d else "") if (d or trim(b["title"])) else ""
    if t == "cards":
        li = []
        for it in b["items"]:
            mk = trim(_s(it.get("mark")))
            if not (trim(it["title"]) or trim(it["body"]) or it["tags"] or mk):
                continue
            li.append("<li" + (' class="k-' + it["tone"] + '"' if _has(CHIP, it.get("tone")) else "") + ">"
                      + ('<span class="cn" aria-hidden="true">' + str(len(li) + 1) + "</span>" if b["numbered"] else "") + "<div>"
                      + ("<h3>" + ('<span class="mark">' + esc(mk) + "</span>" if mk else "") + esc(trim(it["title"])) + "</h3>" if (trim(it["title"]) or mk) else "")
                      + ('<div class="rich md">' + md_render(it["body"]) + "</div>" if trim(it["body"]) else "") + "</div>"
                      + ('<p class="ctags">' + "".join('<span class="chip t-' + g["tone"] + '">' + esc(trim(g["text"])) + "</span>" for g in it["tags"]) + "</p>" if it["tags"] else "")
                      + "</li>")
        li = "".join(li)
        return _section(b, '<ol class="cards' + ("" if b["numbered"] else " plain") + (" grid" if b.get("grid") else "") + '">' + li + "</ol>" if li else "") if (li or trim(b["title"])) else ""
    if t == "steps":
        li = "".join("<li>" + ('<span class="when">' + esc(trim(it["when"])) + "</span>" if trim(it["when"]) else "") + ("<h3>" + esc(trim(it["title"])) + "</h3>" if trim(it["title"]) else "")
                     + _md_or_empty(it["body"]) + "</li>" for it in b["items"] if trim(it["when"]) or trim(it["title"]) or trim(it["body"]))
        return _section(b, '<ol class="steps">' + li + "</ol>" if li else "") if (li or trim(b["title"])) else ""
    if t == "flow":
        li = "".join('<li><div class="fb">' + ("<b>" + esc(trim(it["title"])) + "</b>" if trim(it["title"]) else "") + ("<span>" + esc(trim(it["body"])) + "</span>" if trim(it["body"]) else "") + "</div></li>"
                     for it in b["items"] if trim(it["title"]) or trim(it["body"]))
        return _section(b, '<ol class="flow' + (" end" if b["end"] else "") + '">' + li + "</ol>" if li else "") if (li or trim(b["title"])) else ""
    if t == "bars":
        its = [it for it in b["items"] if trim(it["label"]) or trim(it["value"])]
        mx = 0.0
        for it in its:
            v = _bar_num(it["value"])
            if v > mx:
                mx = v
        d = ""
        for it in its:
            v = _bar_num(it["value"])
            n = int(math.floor(v / mx * 1000 + 0.5)) if mx > 0 and v > 0 else 0
            d += ('<div class="br' + (" k-" + it["tone"] if _has(CHIP, it.get("tone")) else "") + '"><span class="bl">' + esc(trim(it["label"])) + '</span><span class="bt"><i style="width:' + str(n // 10) + ("." + str(n % 10) if n % 10 else "") + '%"></i></span><b class="bv">'
                  + esc(trim(it["value"])) + "</b>" + ('<span class="bn">' + esc(trim(it["note"])) + "</span>" if trim(it["note"]) else "") + "</div>")
        return _section(b, '<div class="bars">' + d + "</div>" if d else "") if (d or trim(b["title"])) else ""
    if t == "compare":
        d = "".join('<div class="cmpc k-' + (it["tone"] if _has(CHIP, it["tone"]) else "neutral") + '">' + ("<h3>" + esc(trim(it["title"])) + "</h3>" if trim(it["title"]) else "") + _md_or_empty(it["body"]) + "</div>"
                    for it in b["items"] if trim(it["title"]) or trim(it["body"]))
        return _section(b, '<div class="cmp">' + d + "</div>" if d else "") if (d or trim(b["title"])) else ""
    if t == "copy":
        c = _copy_text(b["text"])
        return _section(b, '<div class="copy"><pre tabindex="0">' + esc(c) + '</pre><p class="cph">Click the text to select all of it, then copy.</p></div>' if c else "") if (c or trim(b["title"])) else ""
    if t == "quote":
        ps = "".join("<p>" + esc(trim(p)) + "</p>" for p in _paras(b["text"]))
        if not ps and not trim(b["title"]):
            return ""
        return ('<section class="quote" id="s-' + b["id"] + '">' + ("<h2>" + esc(trim(b["title"])) + "</h2>" if trim(b["title"]) else "") + "<figure><blockquote>" + ps + "</blockquote>"
                + ("<figcaption>" + esc(trim(b["cite"])) + "</figcaption>" if trim(b["cite"]) else "") + "</figure></section>")
    if t == "sources":
        out = ""
        for g, items in _source_groups(b):
            out += ("<h3 class=\"srcg\">" + esc(g) + "</h3>" if g else "") + '<ul class="srcs">'
            for it in items:
                hr = safe_href(it["url"])
                tx = esc(trim(it["title"]) or trim(it["url"]))
                out += ("<li>" + ('<a href="' + esc(hr) + '">' + tx + "</a>" if hr else tx) + (' <span class="acc">accessed ' + it["accessed"] + "</span>" if it["accessed"] else "")
                        + (' <span class="acc">\u00b7 ' + esc(trim(it["note"])) + "</span>" if trim(it["note"]) else "") + "</li>")
            out += "</ul>"
        return _section(b, '<div class="sources">' + out + "</div>" if out else "") if (out or trim(b["title"])) else ""
    if t == "files":
        rows = []
        for id_ in b["items"]:
            a = assets.get(id_)
            if not a:
                continue
            note = trim(b["notes"][id_]) if b["desc"] and b["notes"] and id_ in b["notes"] and b["notes"][id_] else ""
            rows.append('<tr><td class="fname">' + esc(a["name"]) + ('<div class="fdesc">' + esc(note) + "</div>" if note else "")
                        + ('<div class="fdesc fp">SHA-256 <code>' + fingerprint(a) + "</code></div>" if doc["options"]["fingerprints"] else "")
                        + '</td><td class="num">' + fmt_size(a["bytes"]) + '</td><td class="act"><a class="dl" id="asset-' + id_ + '" download="' + esc(a["name"])
                        + '" href="data:' + a["type"] + ";base64," + a["b64"] + '">Download</a></td></tr>')
        return (_section(b, '<div class="scroll"><table class="ft"><thead><tr><th scope="col">File</th><th class="num" scope="col">Size</th><th scope="col"><span aria-hidden="true"></span></th></tr></thead><tbody>'
                         + "".join(rows) + "</tbody></table></div>") if rows else "")
    return ""


def _name_of(doc, assets, id_):
    """A readable name for a tab, block or attachment id (used in AI Notes and the Revision Log)."""
    for i, t in enumerate(doc["tabs"]):
        if t["id"] == id_:
            return _tab_name(t, i)
        for b in t["blocks"]:
            if b["id"] == id_:
                return _title(b) or LABEL.get(b["type"], b["type"]) + " block"
    if id_ in assets:
        return assets[id_]["name"]
    return id_


def _names(doc, assets, ids):
    return esc(", ".join(_name_of(doc, assets, x) for x in ids))


def _work_html(doc, assets, w):
    rows = ""
    for key, label in (("task", "Task"), ("stage", "Stage"), ("role", "Role"), ("assignee", "Assigned to"), ("objective", "Objective")):
        if trim(w.get(key, "")):
            rows += "<dt>" + label + "</dt><dd>" + esc(trim(w[key])) + "</dd>"
    if w.get("status"):
        rows += "<dt>Status</dt><dd>" + WORK[w["status"]] + "</dd>"
    for key, label in (("targets", "Work on"), ("sources", "Read")):
        if w.get(key):
            rows += "<dt>" + label + "</dt><dd>" + _names(doc, assets, w[key]) + "</dd>"
    if _paras(w.get("instructions", "")):
        rows += "<dt>Instructions</dt><dd>" + "".join("<p>" + esc(trim(p)) + "</p>" for p in _paras(w["instructions"])) + "</dd>"
    for key, label in (("deliverables", "Deliverables"), ("done", "Done when")):
        if w.get(key):
            rows += "<dt>" + label + "</dt><dd><ul>" + "".join("<li>" + esc(trim(x)) + "</li>" for x in w[key]) + "</ul></dd>"
    if trim(w.get("review", "")):
        rows += "<dt>Review</dt><dd>" + esc(trim(w["review"])) + "</dd>"
    if w.get("base"):
        rows += "<dt>Based on</dt><dd><code>" + w["base"][:12] + "</code></dd>"
    return '<p class="hxk"><strong>Assignment</strong></p><dl class="hxw">' + rows + "</dl>" if rows else ""


def _log_li(doc, assets, e):
    bits = ["<strong>v" + esc(e.get("label") or str(e.get("rev", 0))) + "</strong>"]
    if e.get("at"):
        bits.append(e["at"][:10] + " " + e["at"][11:16] + " UTC")
    who = trim(e.get("by", "")) + (" (" + KINDS[e["kind"]] + ")" if e.get("kind") else "")
    if trim(who):
        bits.append(esc(trim(who)))
    li = "<li>" + " \u00b7 ".join(bits) + (": " + esc(trim(e["summary"])) if trim(e.get("summary", "")) else "")
    if e.get("status"):
        li += ' <span class="hxs">' + WORK[e["status"]] + "</span>"
    if e.get("review"):
        li += ' <span class="hxs">Needs review</span>'
    if trim(e.get("task", "")):
        li += '<br><span class="hxm">Task: ' + esc(trim(e["task"])) + "</span>"
    if e.get("blocks"):
        li += '<br><span class="hxm">Changed: ' + _names(doc, assets, e["blocks"]) + "</span>"
    if trim(e.get("checks", "")):
        li += '<br><span class="hxm">Checks: ' + esc(trim(e["checks"])) + "</span>"
    if trim(e.get("note", "")):
        li += '<br><span class="hxm">' + esc(trim(e["note"])) + "</span>"
    for q in e.get("questions", []):
        li += '<br><span class="hxm">Question: ' + esc(trim(q)) + "</span>"
    if trim(e.get("next", "")):
        li += '<br><span class="hxm">Next: ' + esc(trim(e["next"])) + "</span>"
    return li + "</li>"


def hx_panels(doc, assets):
    """The AI Notes and Revision Log buttons under the title. Both are collapsed and never printed."""
    out = ""
    ai = doc.get("ai")
    if ai:
        p = ""
        if trim(ai.get("notes", "")):
            p += '<div class="rich md">' + md_render(ai["notes"]) + "</div>"
        for key, label in (("focus", "Focus"), ("protect", "Do not change")):
            if ai.get(key):
                p += '<p class="hxk"><strong>' + label + ":</strong> " + _names(doc, assets, ai[key]) + "</p>"
        if ai.get("work"):
            p += _work_html(doc, assets, ai["work"])
        if p:
            out += '<details class="hx hx-ai" name="hx"><summary>AI Notes</summary>\n<div class="hxp">' + p + "</div></details>\n"
    log = doc["meta"]["log"]
    if log:
        lab = doc["meta"]["rev"]["label"]
        out += ('<details class="hx hx-log" name="hx"><summary>Revision Log' + (' <span class="hxv">v' + esc(lab) + "</span>" if lab else "") + '</summary>\n<div class="hxp"><ul class="hxl">'
                + "".join(_log_li(doc, assets, e) for e in reversed(log)) + "</ul></div></details>\n")
    return out


def chip_html(x):
    m = re.fullmatch(r"\[\[([^\]|]+?)(?:\|(neutral|good|caution|bad))?\]\]", trim(x))
    return '<span class="chip t-' + (m.group(2) or "neutral") + '">' + esc(trim(m.group(1))) + "</span>" if m and trim(m.group(1)) else esc(x)


def _source_groups(b):
    groups, by = [], {}
    for it in b["items"]:
        if not (trim(it["title"]) or trim(it["url"])):
            continue
        g = trim(it["group"])
        if g not in by:
            by[g] = []
            groups.append(g)
        by[g].append(it)
    return [(g, by[g]) for g in groups]


def _slide_list(doc):
    """1.5: the Slide blocks in order, numbered across the whole document, or None when there are none."""
    lst, num = [], {}
    for t in doc["tabs"]:
        for b in t["blocks"]:
            if b["type"] == "slide":
                lst.append(b)
                num[b["id"]] = len(lst)
    return {"list": lst, "num": num} if lst else None


def _flow_parts(parts):
    body = ""
    i = 0
    while i < len(parts):
        if parts[i][1] and i + 1 < len(parts) and parts[i + 1][1]:
            body += '<div class="row2">' + parts[i][0] + parts[i + 1][0] + "</div>\n"
            i += 2
        else:
            body += parts[i][0] + "\n"
            i += 1
    return body


def _slide_jump(slx, k):
    out = ""
    last = None
    for j, s in enumerate(slx["list"]):
        n = j + 1
        lab = trim(s["label"])
        if s["layout"] == "section":
            last = trim(s["title"])
        elif lab and lab != last and s["layout"] != "title":
            out += '<li class="sg">' + esc(lab) + "</li>"
            last = lab
        out += '<li><a href="#slide-' + str(n) + '"' + (' aria-current="true"' if n == k else "") + "><b>" + ("0" if n < 10 else "") + str(n) + "</b>" + esc(trim(s["title"]) or "Slide " + str(n)) + "</a></li>"
    return "<ol>" + out + "</ol>"


def _slide_html(slx, s, k, parts):
    N = len(slx["list"])
    tt = trim(s["title"])
    nm = tt or "Slide " + str(k)
    head = ('<header class="sh" id="r-' + str(k) + '">' + ('<p class="slabel">' + esc(trim(s["label"])) + "</p>" if trim(s["label"]) else "") + ("<h2>" + esc(tt) + "</h2>" if tt else "")
            + ('<p class="slead">' + esc(trim(s["subtitle"])) + "</p>" if trim(s["subtitle"]) else "") + '<a class="hxbtn hxpres sread hxd" href="#slide-' + str(k) + '">Present</a></header>')
    body = _flow_parts(parts)
    ctrl = ('<nav class="sc" aria-label="Slide controls">'
            + ('<a class="hxbtn hxd" href="#slide-' + str(k - 1) + '">\u2190 Previous</a>' if k > 1 else '<span class="hxbtn off hxd">\u2190 Previous</span>')
            + '<details class="sj" name="hxs"><summary class="hxbtn"><span>' + ("0" if k < 10 else "") + str(k) + " \u00b7 " + esc(nm) + '</span></summary><div class="sjp">' + _slide_jump(slx, k) + "</div></details>"
            + '<span class="scount">' + str(k) + " / " + str(N) + "</span>"
            + ('<a class="hxbtn snext hxd" href="#slide-' + str(k + 1) + '">Next \u2192</a>' if k < N else '<span class="hxbtn snext off hxd">Next \u2192</span>')
            + '<a class="hxbtn hxd" href="#r-' + str(k) + '" title="Show this slide in the document">Read view</a><label class="hxbtn hxph" for="hx-fl">Read view</label>'
            + '<span class="sth" role="group" aria-label="Colour theme">' + "".join('<label for="hx-th-' + t + '">' + THEMES[t] + "</label>" for t in THEMES) + "</span>"
            + '<span class="shint">Full screen: <kbd>F11</kbd> \u00b7 Mac <kbd>\u2303\u2318F</kbd></span></nav>')
    ps = _paras(s["notes"])
    notes = ('<details class="snotes" name="hxs"><summary><span class="sn-r">Speaker notes</span><span class="sn-p">Notes</span></summary><div class="snp"><p class="sn-h">Speaker notes</p>'
             + "".join("<p>" + esc(trim(p)) + "</p>" for p in ps) + "</div></details>") if ps else ""
    return ('<div class="sl l-' + (s["layout"] if _has(LAYOUTS, s["layout"]) else "content") + '" id="slide-' + str(k) + '"><div class="sf">' + head + ('<div class="sb">' + body + "</div>" if body else "")
            + ('<p class="sfoot">' + esc(trim(s["foot"])) + "</p>" if trim(s["foot"]) else "") + '</div><div class="sbar">' + ctrl + notes + "</div></div>\n")


def _flow_units(parts):
    """1.5.1: a part of a tab as it is drawn: [html, contents entries]. Two half-width blocks side by side are one unit."""
    out = []
    i = 0
    while i < len(parts):
        if parts[i][1] and i + 1 < len(parts) and parts[i + 1][1]:
            out.append(['<div class="row2">' + parts[i][0] + parts[i + 1][0] + "</div>\n", parts[i][2] + parts[i + 1][2]])
            i += 2
        else:
            out.append([parts[i][0] + "\n", parts[i][2]])
            i += 1
    return out


def _chapters(units, toc, id_, count):
    """1.5.1: links inside a page do nothing in the iPhone file preview, so tabs, and the contents on narrow screens, are radio
    buttons with labels. A tab's top-level contents entries become its chapters. count[0] keeps the largest number of chapters."""
    top = len([e for e in toc if not e["sub"]]) > 1
    ch = []
    nm = "c-" + id_
    for h, es in units:
        n = [e["t"] for e in es if (not e["sub"] if top else not e["g"])]
        if n or not ch:
            ch.append([" \u00b7 ".join(n) or "Start", ""])
        ch[-1][1] += h
    if len(ch) < 2:
        return "".join(u[0] for u in units)
    count[0] = max(count[0], len(ch))
    return ('<input type="radio" class="cr" name="' + nm + '" id="' + nm + '-0" checked>' + "".join('<input type="radio" class="cr" name="' + nm + '" id="' + nm + "-" + str(k + 1) + '">' for k in range(len(ch)))
            + '\n<nav class="chaps" aria-label="Sections"><label for="' + nm + '-0">All</label>' + "".join('<label for="' + nm + "-" + str(k + 1) + '">' + esc(c[0]) + "</label>" for k, c in enumerate(ch)) + "</nav>\n"
            + "".join('<div class="ch">\n' + c[1] + ('<p class="chnext"><label for="' + nm + "-" + str(k + 2) + '">Next: ' + esc(ch[k + 1][0]) + " \u2192</label></p>\n" if k + 1 < len(ch) else "") + "</div>\n" for k, c in enumerate(ch)))


def _cross_links(body, ti, doc):
    """A link in the text to a tab, or to a block in another tab, opens that tab."""
    if len(doc["tabs"]) < 2 or '<a href="#' not in body:
        return body
    where = {}
    for k, t in enumerate(doc["tabs"]):
        where["t-" + t["id"]] = k
        for b in t["blocks"]:
            where["s-" + b["id"]] = k

    def f(m):
        k = where.get(m.group(1))
        if k is None or (k == ti and m.group(1)[0] == "s"):
            return m.group(0)
        return '<label class="xl" for="k-' + doc["tabs"][k]["id"] + '">' + m.group(2) + "</label>"
    return re.sub(r'<a href="#([ts]-[^"]*)">([\s\S]*?)</a>', f, body)


def tab_css(n, m):
    """Which panel, tab label and chapter is on: by position, so the rule depends only on how many there are."""
    def each(a, b, f):
        return ",".join(f.replace("K+", str(k + 1)).replace("K", str(k)) for k in range(a, b + 1))
    on = "{color:var(--strong);background:var(--card);box-shadow:inset 0 3px 0 var(--accent),inset 1px 0 0 var(--line2),inset -1px 0 0 var(--line2)}"
    fo = "{outline:2px solid var(--focus);outline-offset:-2px}"
    out = ""
    if n > 1:
        out = (each(1, n, ".tr:nth-of-type(K):checked~.panel:nth-of-type(K)") + "{display:block}"
               + each(1, n, ".tr:nth-of-type(K):checked~.tabbar label:nth-of-type(K)") + on
               + each(1, n, ".tr:nth-of-type(K):focus-visible~.tabbar label:nth-of-type(K)") + fo)
    if m > 1:
        out += ("@media screen and (max-width:1199px){" + each(1, m, ".cr:nth-of-type(K+):checked~.ch:nth-of-type(K)") + "{display:block}"
                + each(1, m + 1, ".cr:nth-of-type(K):checked~.chaps label:nth-of-type(K)") + "{background:var(--accent-soft);color:var(--accent-text)}"
                + each(1, m + 1, ".cr:nth-of-type(K):focus-visible~.chaps label:nth-of-type(K)") + fo + "}")
    return out


def _render_tab(t, doc, assets, slx, ti, count):
    pre = []
    groups = []
    g = None
    toc = []
    seen = False

    def add(href, tx, sub, grp=False):
        e = {"href": href, "t": tx, "sub": sub, "g": grp}
        toc.append(e)
        return e
    for b in t["blocks"]:
        if b["type"] == "slide":
            g = (b, slx["num"][b["id"]], [])
            groups.append(g)
            continue
        out = _render_block(b, doc, assets)
        if not out:
            continue
        part = (out, _b(b.get("half")) and b["type"] != "heading", [])
        if g:
            g[2].append(part)
            continue
        if b["type"] == "heading":
            seen = True
            part[2].append(add("#s-" + b["id"], trim(b["text"]), False))
        elif _title(b):
            part[2].append(add("#s-" + b["id"], _title(b), seen))
        pre.append(part)
    units = _flow_units(pre)
    if slx and groups:
        last = None
        grp = False
        if units:
            units = [['<div class="pre">\n' + "".join(u[0] for u in units) + "</div>\n", sum((u[1] for u in units), [])[:1]]]
        for s, n, p in groups:
            lab = trim(s["label"])
            tt = trim(s["title"]) or "Slide " + str(n)
            es = []
            if s["layout"] == "section":
                es.append(add("#r-" + str(n), tt, False))
                last = trim(s["title"])
                grp = True
            else:
                if lab and lab != last and s["layout"] != "title":
                    es.append(add("#r-" + str(n), lab, False, True))
                    grp = True
                last = lab
                es.append(add("#r-" + str(n), tt, grp and s["layout"] != "title"))
            units.append([_slide_html(slx, s, n, p), es])
    if not ((doc["options"]["toc"] or doc["options"].get("nav") is True) and len(toc) > 1):
        return _cross_links("".join(u[0] for u in units), ti, doc)
    return ('<div class="lay">\n<nav class="toc" aria-label="Contents"><p class="toch">' + ("Slides" if slx else "Contents") + "</p><ul>"
            + "".join("<li" + (' class="sub"' if e["sub"] else "") + '><a href="' + e["href"] + '">' + esc(e["t"]) + "</a></li>" for e in toc) + '</ul></nav>\n<div class="col">\n'
            + _cross_links(_chapters(units, toc, t["id"], count), ti, doc) + "</div>\n</div>\n")


def about_html(has_files):
    return ('<details class="about"><summary>About this file</summary>\n<p>This is a Helix document: a single web page that opens in any browser. It contains no scripts and never connects to the internet. '
            + ("Its images and attached files are stored inside this file, so it can be emailed, saved or archived on its own. Use the Download buttons to save attachments." if has_files
               else "Everything it shows is stored inside this file, so it can be emailed, saved or archived on its own.") + "</p>\n"
            + "<p><strong>For AI assistants and other software</strong></p>\n<ul>" + "".join("<li>" + esc(x) + "</li>" for x in ABOUT_AI) + "</ul>\n</details>\n")


def _js_num(f):
    """A number with decimals, written as JavaScript writes it (only parts from a newer version can hold one)."""
    m = re.fullmatch(r"(-?)([0-9]+)(?:\.([0-9]+))?(?:e([+-][0-9]+))?", repr(f))
    if not m:
        return "null"
    whole, frac = m.group(2), m.group(3) or ""
    digits = (whole + frac).lstrip("0")
    n = len(whole) + int(m.group(4) or 0) - (len(whole + frac) - len(digits))
    digits = digits.rstrip("0")
    k = len(digits)
    if not k:
        return "0"
    if k <= n <= 21:
        r = digits + "0" * (n - k)
    elif 0 < n <= 21:
        r = digits[:n] + "." + digits[n:]
    elif -6 < n <= 0:
        r = "0." + "0" * -n + digits
    else:
        r = digits[0] + ("." + digits[1:] if k > 1 else "") + "e" + ("+" if n > 0 else "-") + str(abs(n - 1))
    return m.group(1) + r


def _dumps(obj, sort=False):
    nums = []

    def walk(v):
        if isinstance(v, float):
            nums.append(_js_num(v))
            return "\0%d" % (len(nums) - 1)
        if isinstance(v, list):
            return [walk(x) for x in v]
        if isinstance(v, dict):
            return dict((k, walk(x)) for k, x in v.items())
        return v
    s = json.dumps(walk(obj), ensure_ascii=False, separators=(",", ":"), sort_keys=sort)
    return re.sub(r'"\\u0000([0-9]+)"', lambda m: nums[int(m.group(1))] if int(m.group(1)) < len(nums) else m.group(0), s) if nums else s


def _js_json(obj):
    s = _dumps(obj)
    return s.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def spec_of(doc):
    """The feature level a reader needs for this content: 1.5, or 1.6 when there is a chart."""
    if doc["meta"].get("as"):
        return doc["meta"]["as"]
    if doc["meta"].get("spec") and unknown_blocks(doc):
        return doc["meta"]["spec"]
    return SPEC if any(b["type"] == "chart" for t in doc["tabs"] for b in t["blocks"]) else "1.5"


def data_block(doc, assets):
    meta = {}
    for id_, a in assets.items():
        meta[id_] = {"name": a["name"], "type": a["type"], "bytes": a["bytes"], "sha256": fingerprint(a)}
    m = doc["meta"]
    head = {"format": "helix", "version": FORMAT_VERSION, "spec": spec_of(doc), "id": m["id"], "rev": prune(m["rev"])}
    for k in ("created", "modified", "source"):
        if m.get(k):
            head[k] = m[k]
    if doc["options"]["about"]:
        head["about"] = ABOUT_JSON
    if doc.get("ai"):
        head["ai"] = doc["ai"]
    head.update({"title": doc["title"], "subtitle": doc["subtitle"], "options": doc["options"], "tabs": doc["tabs"], "assets": meta})
    if m["log"]:
        head["log"] = m["log"]
    return head


def _canon(obj):
    """Canonical JSON (sorted keys, no spaces) exactly as the editor's canon() writes it."""
    s = _dumps(obj, True)
    return re.sub("[\ud800-\udfff]", lambda m: "\\u%04x" % ord(m.group(0)), s)


def content_of(doc, assets):
    """What rev.hash covers: everything except the revision record, timestamps and log."""
    c = {"title": doc["title"], "subtitle": doc["subtitle"], "options": doc["options"], "tabs": doc["tabs"],
         "assets": dict((k, fingerprint(a)) for k, a in assets.items())}
    if doc.get("ai"):
        c["ai"] = doc["ai"]
    return c


def hash_of(content):
    return hashlib.sha256(_canon(content).encode("utf-8")).hexdigest()


def content_hash(doc, assets):
    """SHA-256 of the canonical JSON of the document's content (see content_of)."""
    return hash_of(content_of(doc, assets))


def bump_label(label, major=False):
    """1 -> 1.1 -> 1.2; major: 1.2 -> 2."""
    parts = label.split(".") if re.fullmatch(_LABEL, label or "") else ["1"]
    if major:
        return str(int(parts[0]) + 1)
    if len(parts) == 1:
        return parts[0] + ".1"
    return ".".join(parts[:-1] + [str(int(parts[-1]) + 1)])


def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def render(doc, assets, today=None):
    """The complete HTML of a document, identical to what the editor saves."""
    source = _js_json(data_block(doc, assets))
    title = trim(doc["title"]) or "Untitled document"
    slx = _slide_list(doc)
    count = [0]
    if len(doc["tabs"]) < 2:
        body = _render_tab(doc["tabs"][0], doc, assets, slx, 0, count)
    else:
        body = ('<div class="tabs">\n' + "".join('<input type="radio" class="tr" name="hx-tab" id="k-' + t["id"] + '"' + ("" if i else " checked") + ">" for i, t in enumerate(doc["tabs"]))
                + '\n<nav class="tabbar" aria-label="Tabs">' + "".join('<label for="k-' + t["id"] + '">' + esc(_tab_name(t, i)) + "</label>" for i, t in enumerate(doc["tabs"])) + "</nav>\n"
                + "".join('<div class="panel" id="t-' + t["id"] + '">\n<h2 class="ptitle">' + esc(_tab_name(t, i)) + "</h2>\n" + _render_tab(t, doc, assets, slx, i, count) + "</div>\n" for i, t in enumerate(doc["tabs"]))
                + "</div>\n")
    tabcss = tab_css(len(doc["tabs"]), count[0])
    f = doc["options"]["footer"]
    foot = ""
    if f and f["on"]:
        if f["date"]:
            d = datetime.date(int(f["date"][:4]), int(f["date"][5:7]), int(f["date"][8:10]))
        else:
            d = today or datetime.date.today()
        bits = []
        if trim(f["author"]):
            bits.append(esc(trim(f["author"])))
        if trim(f["version"]):
            bits.append("Version " + esc(trim(f["version"])))
        bits.append("Updated " + esc("%s %d, %d" % (_MONTHS[d.month - 1], d.day, d.year)))
        foot = '<footer class="meta">' + ' <span aria-hidden="true">\u00b7</span> '.join(bits) + "</footer>\n"
    lg = assets.get(doc["options"]["logo"])
    st = doc["options"]["status"] if doc["options"]["status"] in STATUS else ""
    op = doc["options"]
    eb = trim(op.get("eyebrow", ""))
    facts = op.get("facts", [])
    th = op.get("theme") if _has(THEMES, op.get("theme")) else "green"
    h1 = ('<header class="top">\n' + ('<img class="logo" id="asset-' + doc["options"]["logo"] + '" alt="Logo" src="data:' + lg["type"] + ";base64," + lg["b64"] + '">\n' if lg else "")
          + '<div class="ht">\n' + ('<p class="status st-' + st + '">' + STATUS[st] + "</p>\n" if st else "") + ('<p class="eyebrow">' + esc(eb) + "</p>\n" if eb else "")
          + "<h1" + (' class="lg"' if op.get("titleSize") == "large" else "") + ">" + esc(title) + "</h1>\n"
          + ('<p class="sub">' + esc(trim(doc["subtitle"])) + "</p>\n" if trim(doc["subtitle"]) else "")
          + ('<ul class="facts">' + "".join("<li>" + esc(trim(x)) + "</li>" for x in facts) + "</ul>\n" if facts else "") + "</div>\n</header>\n")
    bar = ('<div class="hxbar">\n' + hx_panels(doc, assets) + ('<input type="checkbox" class="vh hxfl" id="hx-fl"><label class="hxbtn hxpres hxph" for="hx-fl">Present</label><a class="hxbtn hxpres hxd" href="#slide-1">Present</a>\n' if slx else "") + '<span class="sp"></span>\n<div class="thsw" role="radiogroup" aria-label="Colour theme">'
           + "".join('<input type="radio" class="vh" name="hx-theme" id="hx-th-' + k + '"' + (" checked" if k == th else "") + '><label for="hx-th-' + k + '">' + THEMES[k] + "</label>" for k in THEMES) + "</div>\n"
           + ("" if op.get("edit") is False else '<a class="hxbtn hxedit" href="' + EDIT_URL + '" target="_blank" rel="noopener noreferrer" title="Open the Green Helix Document Editor, then drop this file into it">Edit</a>\n')
           + "</div>\n")
    n_files = len(assets) - (1 if doc["options"]["logo"] in assets else 0)
    return ('<!DOCTYPE html>\n<html lang="en" data-theme="' + th + '"' + (' data-view="present"' if slx and op.get("view") == "present" else "") + (" data-long" if sum(len(t["blocks"]) for t in doc["tabs"]) >= 60 else "") + '>\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            + '<meta http-equiv="Content-Security-Policy" content="' + DOC_CSP + '">\n<meta name="generator" content="' + GENERATOR + '">\n'
            + "<title>" + esc(title) + "</title>\n" + ('<link rel="icon" href="data:' + lg["type"] + ";base64," + lg["b64"] + '">\n' if lg and lg["bytes"] <= ICON_MAX else "")
            + '<script type="application/json" id="doc-source">' + source + "</script>\n<style>" + DOC_CSS + (SLIDE_CSS if slx else "") + (CHART_CSS if any(b["type"] == "chart" for t in doc["tabs"] for b in t["blocks"]) else "") + tabcss + ("" if op.get("font") == "system" else DOC_FONT) + "</style>\n</head>\n<body>\n"
            + ("" if op.get("progress") is False else '<div class="hxprog" aria-hidden="true"></div>\n') + "<main>\n"
            + h1 + bar + body + foot + (about_html(n_files > 0) if doc["options"]["about"] else "") + "</main>\n</body>\n</html>\n")


# ---------------------------------------------------------------------------
# Loading: a port of the editor's loader. It accepts the JSON stored in a document
# (and the older layouts) and returns a clean document plus its attachments.
# ---------------------------------------------------------------------------
_BLOCK_TYPES = ("heading", "text", "markdown", "images", "table", "chart", "collapsible", "checklist", "callout", "files", "stats", "cards", "sources",
                "steps", "flow", "bars", "compare", "copy", "quote", "slide")


def _s(x):
    """JavaScript's String(x) for values that come out of JSON."""
    if isinstance(x, str):
        return x
    if x is None:
        return ""
    if x is True:
        return "true"
    if x is False:
        return "false"
    if isinstance(x, float) and x == int(x) and abs(x) < 1e21:
        return str(int(x))
    if isinstance(x, list):
        return ",".join(_s(i) for i in x)
    if isinstance(x, dict):
        return "[object Object]"
    return str(x)


def _b(x):
    """JavaScript truthiness (an empty list or object is true, unlike Python)."""
    if x is None or x is False:
        return False
    if isinstance(x, (int, float)):
        return x != 0 and x == x
    if isinstance(x, str):
        return x != ""
    return True


def _or(a, b):
    return a if _b(a) else b


def _has(d, k):
    return isinstance(k, str) and k in d


class IdMaker(object):
    """Deterministic ids, so the same input always produces the same file."""

    def __init__(self, seed=""):
        self.n = 0
        self.seed = seed

    def next(self):
        self.n += 1
        return "a" + hashlib.sha1(("%s/%d" % (self.seed, self.n)).encode("utf-8")).hexdigest()[:12]


# Version 1.1 metadata: document identity, revision record, AI Notes and Revision Log.
# Every rule here has a twin in the editor's loader, so both read a file the same way.
_ID = r"[A-Za-z0-9][A-Za-z0-9._:-]{0,63}"
_DOCID = r"[A-Za-z0-9][A-Za-z0-9._:-]{5,63}"
_HASH = r"[0-9a-f]{64}"
_TIME = r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z"
_LABEL = r"[0-9]{1,6}(?:\.[0-9]{1,6}){0,3}"


def prune(o):
    """Drop empty values ('' , [] and None) so the data block stays small."""
    return dict((k, v) for k, v in o.items() if not (v is None or (isinstance(v, str) and v == "") or (isinstance(v, list) and not v)))


def _match(rx, x):
    return x if isinstance(x, str) and re.fullmatch(rx, x) else ""


def _int(x):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or x != x or x < 0 or x > 1e9 or x != int(x):
        return 0
    return int(x)


def _lf(s):
    return s.replace("\r\n", "\n").replace("\r", "\n")


def _ids(v, known=None):
    out = []
    for x in (v if isinstance(v, list) else []):
        if isinstance(x, str) and re.fullmatch(_ID, x) and x not in out and (known is None or x in known):
            out.append(x)
    return out


def _strs(v):
    return [x for x in v if isinstance(x, str) and trim(x)] if isinstance(v, list) else []


def norm_work(w):
    if not isinstance(w, dict):
        return None
    o = prune({"task": _s(w.get("task")), "stage": _s(w.get("stage")), "role": _s(w.get("role")), "assignee": _s(w.get("assignee")),
               "status": w.get("status") if _has(WORK, w.get("status")) else "", "objective": _lf(_s(w.get("objective"))),
               "instructions": _lf(_s(w.get("instructions"))), "targets": _ids(w.get("targets")), "sources": _ids(w.get("sources")),
               "deliverables": _strs(w.get("deliverables")), "done": _strs(w.get("done")), "review": _lf(_s(w.get("review"))),
               "base": _match(_HASH, w.get("base"))})
    return o or None


def norm_ai(a, known):
    if not isinstance(a, dict):
        return None
    o = prune({"notes": _lf(_s(a.get("notes"))), "focus": _ids(a.get("focus"), known), "protect": _ids(a.get("protect"), known), "work": norm_work(a.get("work"))})
    return o or None


def norm_entry(e):
    if not isinstance(e, dict):
        return None
    return prune({"rev": _int(e.get("rev")), "label": _match(_LABEL, e.get("label")), "at": _match(_TIME, e.get("at")), "by": _s(e.get("by")),
                  "kind": e.get("kind") if _has(KINDS, e.get("kind")) else "", "summary": _lf(_s(e.get("summary"))), "blocks": _ids(e.get("blocks")),
                  "status": e.get("status") if _has(WORK, e.get("status")) else "", "checks": _lf(_s(e.get("checks"))), "note": _lf(_s(e.get("note"))),
                  "task": _s(e.get("task")), "questions": _strs(e.get("questions")), "next": _lf(_s(e.get("next"))), "review": True if e.get("review") is True else None})


def norm_meta(data):
    rev = data.get("rev") if isinstance(data.get("rev"), dict) else {}
    src = data.get("source") if isinstance(data.get("source"), dict) else {}
    log = data.get("log") if isinstance(data.get("log"), list) else []
    return {"id": _match(_DOCID, data.get("id")),
            "rev": {"n": _int(rev.get("n")), "label": _match(_LABEL, rev.get("label")), "hash": _match(_HASH, rev.get("hash")), "parent": _match(_HASH, rev.get("parent"))},
            "created": _match(_TIME, data.get("created")), "modified": _match(_TIME, data.get("modified")),
            "source": prune({"system": _s(src.get("system")), "ref": _s(src.get("ref"))}) or None,
            "log": [x for x in (norm_entry(e) for e in log) if x is not None], "spec": newer_spec(data.get("spec"))}


def new_doc_id():
    import secrets
    return "hx-" + secrets.token_hex(8)


def known_ids(doc):
    s = set()
    for t in doc["tabs"]:
        s.add(t["id"])
        for b in t["blocks"]:
            s.add(b["id"])
    return s


def _plain(v):
    """A copy the way JavaScript reads it: 1.0 is 1, a very large whole number is rounded, and number-like names come first."""
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return float(v) if abs(v) > 2 ** 53 else int(v) if v == int(v) else v
    if isinstance(v, list):
        return [_plain(x) for x in v]
    if isinstance(v, dict):
        n = sorted((k for k in v if re.fullmatch(r"0|[1-9][0-9]{0,9}", k) and int(k) < 4294967295), key=int)
        return dict((k, _plain(v[k])) for k in n + [k for k in v if k not in n])
    return v


def load_data(data, find, ids=None):
    """data: parsed JSON. find(id) -> dict(name, type, b64, hint) or None.
    Returns (doc, assets, missing, bad)."""
    ids = ids or IdMaker()
    if isinstance(data.get("tabs"), list):
        tabs_in = data["tabs"]
    elif isinstance(data.get("blocks"), list):
        tabs_in = [{"title": "", "blocks": data["blocks"]}]
    else:
        raise ValueError("The data in this file is not in a format this tool knows.")
    op = data.get("options") if isinstance(data.get("options"), dict) else {}
    fo = op.get("footer") if isinstance(op.get("footer"), dict) else {}
    info = data.get("assets") if isinstance(data.get("assets"), dict) else {}
    nd = {"title": _s(data.get("title")), "subtitle": _s(data.get("subtitle")),
          "options": {"toc": _b(op.get("toc")), "accent": op.get("accent") if _has(ACCENTS, op.get("accent")) else "green",
                      "footer": {"on": _b(fo.get("on")), "author": _s(fo.get("author")), "version": _s(fo.get("version")),
                                 "date": fo.get("date") if isinstance(fo.get("date"), str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", fo.get("date")) else ""},
                      "logo": "", "status": op.get("status") if _has(STATUS, op.get("status")) else "", "fingerprints": _b(op.get("fingerprints")), "about": _b(op.get("about"))},
          "tabs": []}
    # Settings added in 1.2 are kept only when used, so older files keep their exact form and hash.
    if trim(_s(op.get("eyebrow"))):
        nd["options"]["eyebrow"] = _s(op.get("eyebrow"))
    if _strs(op.get("facts")):
        nd["options"]["facts"] = _strs(op.get("facts"))
    if op.get("titleSize") == "large":
        nd["options"]["titleSize"] = "large"
    if op.get("nav") is True:
        nd["options"]["nav"] = True
    # Settings added in 1.3, likewise kept only when they differ from the default.
    if _has(THEMES, op.get("theme")) and op.get("theme") != "green":
        nd["options"]["theme"] = op["theme"]
    if op.get("font") == "system":
        nd["options"]["font"] = "system"
    if op.get("progress") is False:
        nd["options"]["progress"] = False
    if op.get("edit") is False:
        nd["options"]["edit"] = False
    if op.get("view") == "present":
        nd["options"]["view"] = "present"
    assets = {}
    state = {"missing": 0, "bad": [], "seen": set()}
    taken = {}
    strange = []

    def keep(id_):
        id_ = _s(id_)
        if re.fullmatch(r"a[a-z0-9]{6,24}", id_) and id_ not in state["seen"]:
            state["seen"].add(id_)
            return id_
        while True:
            n = ids.next()
            if n not in state["seen"]:
                break
        state["seen"].add(n)
        return n

    def take(id_):
        id_ = _s(id_)
        el = find(id_)
        if not el:
            state["missing"] += 1
            return None
        m = info.get(id_) if isinstance(info.get(id_), dict) else {}
        nid = keep(id_)
        b64 = el["b64"]
        pad = 2 if b64[-2:] == "==" else 1 if b64[-1:] == "=" else 0
        a = {"name": _s(m.get("name")) or el.get("hint") or "file", "type": clean_type(el["type"]), "b64": b64, "bytes": len(b64) * 3 // 4 - pad}
        if "sha" in el:  # light reads (outline, get, diff) know the fingerprint and size without the bytes
            a["sha"], a["bytes"] = el["sha"], el["bytes"]
        assets[nid] = a
        taken.setdefault(id_, nid)
        if m.get("sha256") and fingerprint(a) != m.get("sha256"):
            state["bad"].append(a["name"])
        return nid

    for tin in tabs_in:
        tin = tin if isinstance(tin, dict) else {}
        tab = {"id": keep(tin.get("id")), "title": _s(tin.get("title")), "blocks": []}
        nd["tabs"].append(tab)
        for s in (tin.get("blocks") if isinstance(tin.get("blocks"), list) else []):
            if not isinstance(s, dict):
                continue
            t = s.get("type")
            t = {"gallery": "images", "attachments": "files"}.get(t, t) if isinstance(t, str) else None
            if t == "keyvalues":
                items = s.get("items") if isinstance(s.get("items"), list) else []
                s = dict(s)
                s["rows"] = [["Detail", "Value"]] + [[_s(it.get("label")), _s(it.get("value"))] for it in items if isinstance(it, dict) and (trim(_s(it.get("label"))) or trim(_s(it.get("value"))))]
                t = "table"
            if not isinstance(t, str) or not t:
                continue
            if t not in _BLOCK_TYPES:  # made with a newer version: kept exactly as it is
                u = _plain(s)
                u["id"] = keep(s.get("id"))
                tab["blocks"].append(u)
                strange.append(u)
                continue
            b = {"id": keep(s.get("id")), "type": t}
            if t == "heading":
                b["text"] = _s(s.get("text"))
            elif t == "slide":
                b["layout"] = s.get("layout") if _has(LAYOUTS, s.get("layout")) else "content"
                b["label"] = _s(s.get("label"))
                b["title"] = _s(s.get("title"))
                b["subtitle"] = _s(s.get("subtitle"))
                b["foot"] = _s(s.get("foot"))
                b["notes"] = _s(s.get("notes")).replace("\r\n", "\n").replace("\r", "\n")
            else:
                b["title"] = _s(s.get("title"))
                b["half"] = _b(s.get("half"))
                if t == "text":
                    h = s.get("html") if s.get("html") is not None else ("<p>" + esc(_s(s.get("text"))) + "</p>" if _b(s.get("text")) else "")
                    b["html"] = sanitize(_s(h))
                if t == "markdown":
                    b["md"] = _s(s.get("md") if s.get("md") is not None else s.get("text")).replace("\r\n", "\n").replace("\r", "\n")
                if t == "images":
                    raw = s.get("items") if _b(s.get("items")) else [{"asset": a} for a in (_or(s.get("assets"), []))]
                    items = []
                    for it in raw:
                        it = it if isinstance(it, dict) else {}
                        id_ = take(it.get("asset"))
                        if id_:
                            items.append({"asset": id_, "caption": _s(it.get("caption"))})
                    b["items"] = items
                    if s.get("style") == "logos":
                        b["style"] = "logos"
                if t == "files":
                    b["items"] = []
                    b["desc"] = _b(s.get("desc"))
                    b["notes"] = {}
                    notes = s.get("notes") if isinstance(s.get("notes"), dict) else {}
                    for old in _or(s.get("items"), _or(s.get("assets"), [])):
                        id_ = take(old)
                        n = notes.get(_s(old))
                        if id_:
                            b["items"].append(id_)
                            if _b(n):
                                b["notes"][id_] = _s(n)
                if t == "callout":
                    b["tone"] = s.get("tone") if _has(TONES, s.get("tone")) else "note"
                    b["text"] = _s(s.get("text"))
                if t == "stats":
                    its = s.get("items") if isinstance(s.get("items"), list) else []
                    b["items"] = [{"value": _s(i.get("value") if isinstance(i, dict) else None), "label": _s(i.get("label") if isinstance(i, dict) else None),
                                   "note": _s(i.get("note") if isinstance(i, dict) else None)} for i in its] or [{"value": "", "label": "", "note": ""}]
                if t == "cards":
                    its = s.get("items") if isinstance(s.get("items"), list) else []
                    b["numbered"] = s.get("numbered") is not False
                    if s.get("grid") is True:
                        b["grid"] = True
                    b["items"] = []
                    for i in its:
                        i = i if isinstance(i, dict) else {}
                        tg = i.get("tags") if isinstance(i.get("tags"), list) else []
                        c = {"title": _s(i.get("title")), "body": _s(i.get("body")).replace("\r\n", "\n").replace("\r", "\n"),
                             "tags": [{"text": _s(g.get("text")), "tone": g.get("tone") if _has(CHIP, g.get("tone")) else "neutral"}
                                      for g in tg if isinstance(g, dict) and trim(_s(g.get("text")))]}
                        if trim(_s(i.get("mark"))):
                            c["mark"] = _s(i.get("mark"))
                        if _has(CHIP, i.get("tone")):
                            c["tone"] = i["tone"]
                        b["items"].append(c)
                    if not b["items"]:
                        b["items"] = [{"title": "", "body": "", "tags": []}]
                if t == "sources":
                    its = s.get("items") if isinstance(s.get("items"), list) else []
                    b["items"] = []
                    for i in its:
                        i = i if isinstance(i, dict) else {}
                        ac = i.get("accessed")
                        b["items"].append({"title": _s(i.get("title")), "url": _s(i.get("url")),
                                           "accessed": ac if isinstance(ac, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", ac) else "",
                                           "group": _s(i.get("group")), "note": _s(i.get("note"))})
                    if not b["items"]:
                        b["items"] = [{"title": "", "url": "", "accessed": "", "group": "", "note": ""}]
                if t in ("steps", "flow", "bars", "compare"):
                    its = [i if isinstance(i, dict) else {} for i in (s.get("items") if isinstance(s.get("items"), list) else [])]
                    lf = lambda x: _s(x).replace("\r\n", "\n").replace("\r", "\n")
                    if t == "steps":
                        b["items"] = [{"when": _s(i.get("when")), "title": _s(i.get("title")), "body": lf(i.get("body"))} for i in its] or [{"when": "", "title": "", "body": ""}]
                    if t == "flow":
                        b["end"] = _b(s.get("end"))
                        b["items"] = [{"title": _s(i.get("title")), "body": _s(i.get("body"))} for i in its] or [{"title": "", "body": ""}]
                    if t == "bars":
                        b["items"] = [dict({"label": _s(i.get("label")), "value": _s(i.get("value")), "note": _s(i.get("note"))}, **({"tone": i["tone"]} if _has(CHIP, i.get("tone")) else {})) for i in its] or [{"label": "", "value": "", "note": ""}]
                    if t == "compare":
                        b["items"] = ([{"title": _s(i.get("title")), "body": lf(i.get("body")), "tone": i.get("tone") if _has(CHIP, i.get("tone")) else "neutral"} for i in its]
                                      or [{"title": "", "body": "", "tone": "neutral"}])
                if t == "copy":
                    b["text"] = _s(s.get("text")).replace("\r\n", "\n").replace("\r", "\n")
                if t == "quote":
                    b["text"] = _s(s.get("text"))
                    b["cite"] = _s(s.get("cite"))
                if t == "collapsible":
                    its = s.get("items") if isinstance(s.get("items"), list) else []
                    b["items"] = [{"summary": _s(i.get("summary") if isinstance(i, dict) else None), "body": _s(i.get("body") if isinstance(i, dict) else None)} for i in its]
                    if not b["items"]:
                        b["items"] = [{"summary": "", "body": ""}]
                if t == "checklist":
                    its = s.get("items") if isinstance(s.get("items"), list) else []
                    b["items"] = [{"text": _s(i.get("text") if isinstance(i, dict) else None), "done": isinstance(i, dict) and _b(i.get("done"))} for i in its]
                    if not b["items"]:
                        b["items"] = [{"text": "", "done": False}]
                if t == "table":
                    rows = list(s.get("rows")) if isinstance(s.get("rows"), list) else []
                    if isinstance(s.get("columns"), list):
                        rows.insert(0, s["columns"])
                    rows = [r for r in rows if isinstance(r, list)]
                    w = max([len(r) for r in rows] + [1])
                    b["rows"] = [[_s(r[k]) if k < len(r) else "" for k in range(w)] for r in rows]
                    if not b["rows"]:
                        b["rows"] = [["Column 1"], [""]]
                    if len(b["rows"]) < 2:
                        b["rows"].append(["" for _ in b["rows"][0]])
                if t == "chart":
                    b["kind"] = s["kind"] if isinstance(s.get("kind"), str) and s["kind"] in CHARTS else "column"
                    rows = list(s.get("rows")) if isinstance(s.get("rows"), list) else []
                    if isinstance(s.get("columns"), list):
                        rows.insert(0, s["columns"])
                    rows = [r for r in rows if isinstance(r, list)]
                    w = max([len(r) for r in rows] + [2])
                    b["rows"] = [[_s(r[k]) if k < len(r) else "" for k in range(w)] for r in rows] or [["", ""], ["", ""]]
                    if len(b["rows"]) < 2:
                        b["rows"].append(["" for _ in b["rows"][0]])
                    if s.get("values") is True:
                        b["values"] = True
                    tv = s.get("target") if isinstance(s.get("target"), dict) else {}
                    if trim(_s(tv.get("value"))):
                        b["target"] = {"value": _s(tv.get("value")), "label": _s(tv.get("label"))}
                    if trim(_s(s.get("note"))):
                        b["note"] = _s(s.get("note"))
            tab["blocks"].append(b)
    if not nd["tabs"]:
        nd["tabs"].append({"id": keep(""), "title": "", "blocks": []})
    def adopt(v):
        """Blocks from a newer version bring along the files they mention."""
        if isinstance(v, str):
            if v not in info or (v not in taken and not take(v)):
                return v
            return taken[v]
        if isinstance(v, list):
            return [adopt(x) for x in v]
        if isinstance(v, dict):
            return dict((adopt(k), adopt(x)) for k, x in v.items())
        return v
    if op.get("logo"):
        lg = take(op["logo"])
        if lg:
            nd["options"]["logo"] = lg
    for u in strange:
        for k in list(u):
            if k not in ("id", "type"):
                u[k] = adopt(u[k])
    nd["ai"] = norm_ai(data.get("ai"), known_ids(nd))
    m = norm_meta(data)
    if not m["id"]:
        m["id"] = new_doc_id()
    if m["rev"]["n"] < 1:
        m["rev"]["n"] = 1
    if not m["rev"]["label"]:
        m["rev"]["label"] = str(m["rev"]["n"])
    if not m["rev"]["hash"]:
        m["rev"]["hash"] = content_hash(nd, assets)
    nd["meta"] = m
    return nd, assets, state["missing"], state["bad"]
