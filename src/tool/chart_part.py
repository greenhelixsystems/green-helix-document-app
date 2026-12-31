# ---------------------------------------------------------------------------
# 1.6: charts. A chart is drawn as HTML and SVG from its rows: the first row names the series, the first column names
# the points. The editor does the same arithmetic in the same order, so both write the same page.
# ---------------------------------------------------------------------------
import math

_CNUM = re.compile(r"(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)")
_CMULT = {"k": 1000, "K": 1000, "M": 1000000, "B": 1000000000, "T": 1000000000000}


def _ct_cell(s):
    return trim(_s(s)).replace(",", "").replace("\u2212", "-")


def _ct_num(s):
    s = _ct_cell(s)
    m = _CNUM.search(s)
    if not m:
        return None
    v = float(m.group(0))
    z = s[m.end():]
    a = s[:m.start()].replace(" ", "")
    if re.match(r"[kKMBT](?![A-Za-z])", z):
        v = v * _CMULT[z[0]]
    if not v <= 1e15:
        return None
    if v > 0 and (re.fullmatch(r"-[^0-9A-Za-z]*", a) or re.search(r"[^0-9A-Za-z]-\Z", a) or (s[:1] == "(" and s[-1:] == ")")):
        return -v
    return v


def _ct_affix(cells):
    """What stands before and after the numbers, when all of them agree: $ and %, for example."""
    pre = suf = None
    same = [True, True]
    short = False
    for s in cells:
        s = _ct_cell(s)
        m = _CNUM.search(s)
        if not m:
            continue
        a = re.sub(r"[-+( ]", "", s[:m.start()])
        z = s[m.end():]
        if re.match(r"[kK](?![A-Za-z])", z):
            short = True
        z = re.sub(r"\A[kKMBT](?![A-Za-z])", "", z).replace(")", "")
        if pre is None:
            pre, suf = a, z
        if pre != a:
            same[0] = False
        if suf != z:
            same[1] = False
    return [pre if pre is not None and same[0] and len(pre) < 4 else "", suf if suf is not None and same[1] and len(suf) < 4 else "", short]


def _ct_dec(x):
    d = 0
    t = 1
    while d < 9:
        y = x * t
        if abs(y - math.floor(y + 0.5)) < 1e-6:
            return d
        t *= 10
        d += 1
    return d


def _ct_fix(v, d):
    """A number with d decimals and thousands separators: [sign, digits]."""
    if abs(v) >= 1e11:
        d = 0
    n = int(math.floor(abs(v) * 10 ** d + 0.5))
    neg = v < 0 and n > 0
    s = str(n).rjust(d + 1, "0")
    f = "." + s[len(s) - d:] if d else ""
    s = s[:len(s) - d]
    o = ""
    while len(s) > 3:
        o = "," + s[-3:] + o
        s = s[:-3]
    return ["\u2212" if neg else "", s + o + f]


def _ct_unit(m, start):
    return (1e12, "T") if m >= 1e12 else (1e9, "B") if m >= 1e9 else (1e6, "M") if m >= 1e6 else (1000, "K") if m >= start else (1, "")


def _ct_text(v, d, ax, u):
    x = _ct_fix(v / u[0], d)
    return x[0] + ax[0] + x[1] + (u[1] if re.search("[1-9]", x[1]) else "") + ax[1]


def _ct_total(v, d, ax):
    """A total, in full below a million, otherwise short: $1.25M. When the cells use K, so does the total."""
    u = _ct_unit(abs(v), 1000 if ax[2] else 1e6)
    if u[0] == 1:
        return _ct_text(v, d, ax, u)
    x = _ct_fix(v / u[0], 2)
    return x[0] + ax[0] + re.sub(r"\.?0+\Z", "", x[1]) + u[1] + ax[1]


def _ct_scale(lo, hi):
    raw = (hi - lo) / 4
    p = 1
    if not raw > 1e-9:
        raw = 0.25
    while p * 10 <= raw:
        p *= 10
    while p > raw:
        p /= 10
    s = raw / p
    s = (1 if s <= 1 else 2 if s <= 2 else 2.5 if s <= 2.5 else 5 if s <= 5 else 10) * p
    return s, int(math.floor(lo / s + 1e-9)), int(math.ceil(hi / s - 1e-9))


def _ct_ten(n):
    return str(n // 10) + ("." + str(n % 10) if n % 10 else "")


def chart_rows(b):
    return [r for r in b["rows"][1:] if any(trim(x) for x in r)]


def _chart_html(b):
    rows = chart_rows(b)
    kind = b["kind"] if _has(CHARTS, b["kind"]) else "column"
    head = b["rows"][0]
    ns = min(len(head) - 1, 6)
    n = len(rows)
    vals = [[_ct_num(r[k + 1]) for k in range(ns)] for r in rows]
    cells = [rows[i][k + 1] for i in range(n) for k in range(ns) if vals[i][k] is not None and (kind != "donut" or not k)]
    if not cells:
        return ""
    ax = _ct_affix(cells)
    dec = max(min(2, _ct_dec(_ct_num(c))) for c in cells)
    names = [trim(head[k + 1]) or "Series " + str(k + 1) for k in range(ns)]
    label = CHARTS[kind] + " chart: " + (names[0] if kind == "donut" else ", ".join(names)) + ". The Data button lists the numbers."
    o = '<figure class="chart v-' + kind + '" role="group" aria-label="' + esc(label) + '">'
    key = ""
    if kind == "donut":
        it = [[trim(r[0]) or "Row " + str(i + 1), vals[i][0], trim(r[1])] for i, r in enumerate(rows) if vals[i][0] is not None and vals[i][0] > 0]
        more = 0
        if len(it) > 6:
            rest = 0
            for x in it[5:]:
                rest += x[1]
                more += 1
            it = it[:5] + [["Other (" + str(more) + ")", rest, _ct_total(rest, dec, ax)]]
        if not it:
            return ""
        tot = 0
        for x in it:
            tot += x[1]
        ring = ""
        cum = 0
        s0 = 0
        for i, x in enumerate(it):
            c = "c0" if more and i == 5 else "c" + str(i + 1)
            cum += x[1]
            s1 = int(math.floor(cum / tot * 1000 + 0.5))
            w = s1 - s0
            dr = max(w - 6, 1) if len(it) > 1 else w
            if w > 0:
                ring += ('<circle class="' + c + '" cx="21" cy="21" r="16" pathLength="100" stroke-dasharray="' + _ct_ten(dr) + " " + _ct_ten(1000 - dr) + '" stroke-dashoffset="'
                         + ("-" + _ct_ten(s0) if s0 else "0") + '"/>')
            s0 = s1
            key += '<li class="' + c + '"><span>' + esc(x[0]) + "</span><b>" + esc(x[2]) + "</b>" + ("" if ax[1] == "%" else "<em>" + _ct_ten(int(math.floor(x[1] / tot * 1000 + 0.5))) + "%</em>") + "</li>"
        return (o + '<div class="cdn"><div class="cring"><svg viewBox="0 0 42 42" aria-hidden="true">' + ring + "</svg>"
                + ("" if ax[1] == "%" else "<p><b>" + esc(_ct_total(tot, dec, ax)) + "</b>" + esc(names[0]) + "</p>") + '</div><ul class="ckey">' + key + "</ul></div></figure>")
    line = kind in ("line", "area")
    tg = _ct_num(b["target"]["value"]) if b.get("target") else None
    seen = []
    for r in vals:
        up = dn = 0
        for x in r:
            if x is None:
                continue
            if kind == "stacked":
                if x > 0:
                    up += x
                else:
                    dn += x
            else:
                seen.append(x)
        if kind == "stacked":
            seen += [up, dn]
    if tg is not None:
        seen.append(tg)
    lo, hi = min(seen), max(seen)
    if not (kind == "line" and lo > 0 and lo > hi * 0.6):
        lo = min(lo, 0)
        hi = max(hi, 0)
    step, a, z = _ct_scale(lo, hi)
    if z <= a:
        z = a + 1
    u = _ct_unit(max(abs(a * step), abs(z * step)), 1e4)
    d = _ct_dec(step / u[0])
    base = a * step
    span = (z - a) * step

    def at(x):
        return max(0, min(1000, int(math.floor((x - base) / span * 1000 + 0.5))))
    ticks = grid = wide = ""
    for k in range(a, z + 1):
        t = esc(_ct_text(k * step, d, ax, u))
        q = _ct_ten(at(k * step))
        ticks += '<span style="bottom:' + q + '%">' + t + "</span>"
        grid += '<i class="cl' + (" z" if k == 0 else "") + '" style="bottom:' + q + '%"></i>'
        if len(t) > len(wide):
            wide = t
    if ns > 1 or not trim(b["title"]):
        key = "".join('<li class="c' + str(k + 1) + '">' + esc(names[k]) + "</li>" for k in range(ns))
    if tg is not None:
        key += '<li class="ctg">' + esc(trim(b["target"]["label"]) or "Target") + " " + esc(trim(b["target"]["value"])) + "</li>"
    z0 = at(0)
    svg = bands = ""
    caps = _b(b.get("values")) and (line or n * (1 if kind == "stacked" else ns) <= 24)
    ends = []
    used = []
    if line:
        for k in range(ns):
            p = area = ""
            seg = []
            last = -1
            for i in range(n + 1):
                v = vals[i][k] if i < n else None
                if v is None:
                    if seg:
                        p += "M" + "L".join(seg) + ("L" + seg[0] if len(seg) == 1 else "")
                        if kind == "area":
                            area += "M" + seg[0].split(" ")[0] + " " + str(1000 - z0) + "L" + "L".join(seg) + "L" + seg[-1].split(" ")[0] + " " + str(1000 - z0) + "Z"
                    seg = []
                    continue
                seg.append(str(int(math.floor((2 * i + 1) * 1000 / (2 * n) + 0.5))) + " " + str(1000 - at(v)))
                last = i
            if area:
                svg += '<path class="a c' + str(k + 1) + '" d="' + area + '"/>'
            if p:
                svg += '<path class="c' + str(k + 1) + '" d="' + p + '"/>'
            ends.append(last)
        svg = '<svg viewBox="0 0 1000 1000" preserveAspectRatio="none" aria-hidden="true">' + svg + "</svg>"
    for i, r in enumerate(rows):
        c = tip = ""
        up = dn = 0
        if line:
            for k in range(ns):
                if caps and i == n - 1 and ends[k] == i:
                    e = at(vals[i][k])
                    if all(abs(y - e) >= 90 for y in used):
                        used.append(e)
                        c += '<b class="cend' + (" m" if n > 12 else "") + '" style="bottom:' + _ct_ten(e) + '%">' + esc(trim(r[k + 1])) + "</b>"
            for k in range(ns):
                v = vals[i][k]
                if v is not None:
                    c += '<s class="c' + str(k + 1) + (" e" if ends[k] == i else "") + '" style="bottom:' + _ct_ten(at(v)) + '%"></s>'
        elif kind == "column":
            for k in range(ns):
                v = vals[i][k]
                c += '<span class="cv c' + str(k + 1) + '">'
                if v:
                    e = at(v)
                    c += "<i" + (' class="n"' if v < 0 else "") + ' style="bottom:' + _ct_ten(min(e, z0)) + "%;height:" + _ct_ten(abs(e - z0)) + '%"></i>'
                if v is not None and caps:
                    x = esc(trim(r[k + 1])) + "</b>"
                    c += '<b class="n" style="top:' + _ct_ten(1000 - at(v)) + '%">' + x if v < 0 else '<b style="bottom:' + _ct_ten(at(v)) + '%">' + x
                c += "</span>"
        else:
            hi_k = lo_k = -1
            for k in range(ns):
                if vals[i][k] is not None and vals[i][k] > 0:
                    hi_k = k
                if vals[i][k] is not None and vals[i][k] < 0:
                    lo_k = k
            c = '<span class="cv">'
            for k in range(ns):
                v = vals[i][k]
                if not v:
                    continue
                if v > 0:
                    a0 = at(up)
                    up += v
                    a1 = at(up)
                else:
                    a1 = at(dn)
                    dn += v
                    a0 = at(dn)
                c += ('<i class="c' + str(k + 1) + (" n" if v < 0 else "") + (" e" if k == (hi_k if v > 0 else lo_k) else "") + '" style="bottom:' + _ct_ten(a0) + "%;height:" + _ct_ten(a1 - a0) + '%"></i>')
            if caps and hi_k >= 0:
                c += '<b style="bottom:' + _ct_ten(at(up)) + '%">' + esc(_ct_total(up + dn, dec, ax)) + "</b>"
            c += "</span>"
        for k in range(ns):
            if vals[i][k] is not None:
                tip += '<span class="c' + str(k + 1) + '">' + esc(names[k]) + "<em>" + esc(trim(r[k + 1])) + "</em></span>"
        if kind == "stacked" and ns > 1 and tip:
            tip += "<span>Total<em>" + esc(_ct_total(up + dn, dec, ax)) + "</em></span>"
        side = "" if n <= 2 else " l" if i * 3 < n else " r" if (i + 1) * 3 > 2 * n else ""
        bands += '<div class="cb' + side + '" tabindex="-1">' + c + ('<span class="ctip"><b>' + esc(trim(r[0]) or "Row " + str(i + 1)) + "</b>" + tip + "</span>" if tip else "") + "</div>"
    wrap = n <= 8
    length = max(len(trim(r[0])) for r in rows)
    s1 = s2 = 1
    if not wrap:
        s1 = max(1, int(math.ceil((length * 7 + 10) * n / 760)))
        s2 = s1 * max(1, int(math.ceil((length * 7 + 10) * n / 300 / s1)))
    xs = "".join("<span></span>" if i % s1 else "<span" + (' class="w"' if i % s2 else "") + ">" + esc(trim(r[0])) + "</span>" for i, r in enumerate(rows))
    return (o + ('<ul class="ckey">' + key + "</ul>" if key else "") + '<div class="cplot"><div class="cy" aria-hidden="true"><em>' + wide + "</em>" + ticks + '</div><div class="cg">' + grid + svg
            + ('<i class="ctl" style="bottom:' + _ct_ten(at(tg)) + '%"></i>' if tg is not None else "") + '<div class="cbs' + (" dense" if n > 40 else "") + (" caps" + (" many" if n * (1 if kind == "stacked" else ns) > 6 else "") if caps and not line else "") + '">' + bands + "</div>"
            + '</div><div class="cx' + (" wrap" if wrap else "") + '">' + xs + "</div></div></figure>")
