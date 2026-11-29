#!/usr/bin/env python3
"""Turn stats.json into an HTML page of 1080x1920 story slides.

Usage:
  python build_slides.py stats.json --out slides.html [--copy copy.json]
      [--theme strava|light|midnight|forest|sunset|mono] [--accent "#hex"] [--units metric|imperial] [--handle "@name"]
      [--title "My 2026 on two wheels"] [--today 2026-11-29]

Each slide is a <section class="s" id="s1">, <section id="s2">, ... that
render.py screenshots one by one. Slides whose data is missing are skipped.

--copy takes a JSON object keyed by slide id (cover, numbers, climb, months,
calendar, years, places, records, style, sports, wrap). Each value may set
"kicker", "title" (HTML allowed, wrap the accent line in <em>), "sub", or
"enabled": false. Anything not set falls back to the defaults below.
"""
import argparse, calendar, datetime as dt, html, json

SPORT_WORDS = {
    "Ride": ("ride", "rides", "on two wheels"), "VirtualRide": ("ride", "rides", "on the trainer"),
    "EBikeRide": ("ride", "rides", "on the e-bike"), "Run": ("run", "runs", "on foot"),
    "TrailRun": ("run", "runs", "on the trails"), "Walk": ("walk", "walks", "on foot"),
    "Hike": ("hike", "hikes", "on the trails"), "Swim": ("swim", "swims", "in the water"),
}

CSS = """
*{margin:0;padding:0;box-sizing:border-box}
body{background:var(--bg);font-family:Inter,"Noto Sans CJK SC","Noto Sans",sans-serif;color:var(--fg)}
.s{width:1080px;height:1920px;position:relative;overflow:hidden;background:var(--bg);padding:140px 96px 200px;display:flex;flex-direction:column}
.k{font-size:34px;letter-spacing:.18em;text-transform:uppercase;color:var(--a);font-weight:700}
.h{font-family:"Inter Display",Inter,sans-serif;font-weight:800;letter-spacing:-.04em;line-height:.92}
.h em{font-style:normal;color:var(--a)}
.t{font-size:110px;margin-top:50px}
.sub{font-size:44px;color:var(--mut);line-height:1.3;font-weight:500;margin-top:40px}
.sub b{color:var(--fg)}
.stripe{position:absolute;height:28px;background:var(--a);transform:rotate(-24deg);width:1700px;left:-300px}
.handle{position:absolute;left:96px;top:70px;font-size:30px;color:var(--dim);font-weight:600;letter-spacing:.04em}
.grid4{display:grid;grid-template-columns:1fr 1fr;margin-top:80px}
.cell{padding:56px 0;border-top:2px solid var(--line)}.cell .v{font-size:150px}.cell .l{font-size:36px;color:var(--mut);margin-top:18px;font-weight:600}
.bars{display:flex;justify-content:space-between;align-items:flex-end;height:720px;margin-top:auto}
.bc{display:flex;flex-direction:column;align-items:center;justify-content:flex-end;flex:1}
.b{border-radius:10px 10px 4px 4px}.bm{margin-top:18px;font-size:26px;color:var(--dim);font-weight:600}.bv{font-size:24px;font-weight:700;margin-bottom:12px;color:var(--fg2)}
.axis{display:flex;justify-content:space-between;font-size:26px;color:var(--faint);font-weight:700;letter-spacing:.1em;margin-top:24px}
.gr{display:flex;align-items:center;gap:5px}.gm{width:120px;font-size:24px;color:var(--dim);font-weight:600}
.gr i{border-radius:50%;background:var(--off);display:block}.gr i.on{background:var(--a);box-shadow:0 0 16px var(--a)}.gr i.x{background:transparent}.gr i.fut{background:var(--fut)}
.wr{display:flex;align-items:center;gap:28px;margin-bottom:34px;font-size:38px;font-weight:600}.wr span{width:90px;color:var(--mut)}.wb{height:58px;border-radius:8px}
.rec{border-top:2px solid var(--line);padding:44px 0}.rec .v{font-size:150px}.u{font-size:56px;color:var(--mut);font-weight:700;letter-spacing:-.02em}.rec .d{font-size:34px;color:var(--dim);margin-top:14px;font-weight:500}
.pl{margin-top:90px}.pl .row{display:flex;justify-content:space-between;align-items:baseline}.pl .n{font-size:44px;font-weight:700}
.pl .bar{height:44px;border-radius:10px;margin:20px 0 14px}.pl .d{font-size:32px;color:var(--dim)}
.yy{display:grid;grid-template-columns:200px 1fr 1fr;margin-top:100px;font-size:36px;font-weight:600;color:var(--mut)}
.yy>div{padding:40px 0;border-top:2px solid var(--line)}.yy .h{font-size:92px;color:var(--fg)}
"""

THEMES = {
    # name: background, text, muted text, accent, non-accent bars, lines/empty dots, description
    "strava":   dict(bg="#0d0d0f", fg="#f5f5f5", a="#FC5200", desc="Default. Near-black with Strava orange."),
    "light":    dict(bg="#f6f5f2", fg="#141416", a="#FC5200", desc="Off-white paper with orange accent."),
    "midnight": dict(bg="#0a1020", fg="#eef2ff", a="#38BDF8", desc="Deep navy with sky blue."),
    "forest":   dict(bg="#0c140f", fg="#f0f5ef", a="#A3E635", desc="Dark green with lime."),
    "sunset":   dict(bg="#160d1a", fg="#fbf1f4", a="#FF3D71", desc="Dark plum with hot pink."),
    "mono":     dict(bg="#000000", fg="#ffffff", a="#ffffff", bar="#5a5a5a", desc="Pure black and white."),
}

def theme_vars(name, accent=None):
    t = dict(THEMES[name]); a = accent or t["a"]
    light = int(t["bg"][1:3], 16) > 128
    mix = (lambda dark, lite: lite if light else dark)
    v = {"--bg": t["bg"], "--fg": t["fg"], "--a": a, "--bar": t.get("bar", t["fg"]),
         "--mut": mix("#9a9aa2", "#5f5f66"), "--dim": mix("#77777f", "#7a7a80"), "--faint": mix("#5d5d66", "#a0a0a6"),
         "--line": mix("#2a2a30", "#dcdad4"), "--off": mix("#26262b", "#e2e0da"), "--fut": mix("#17171a", "#eeece7"),
         "--fg2": mix("#cfcfd4", "#3a3a40"), "--bar0": mix("#3a3a40", "#d4d2cc")}
    if not light and name != "strava":   # tint the neutrals toward the background colour
        v.update({"--line": f"color-mix(in srgb, {t['bg']} 75%, #ffffff 13%)", "--off": f"color-mix(in srgb, {t['bg']} 80%, #ffffff 12%)",
                  "--fut": f"color-mix(in srgb, {t['bg']} 90%, #ffffff 5%)", "--bar0": f"color-mix(in srgb, {t['bg']} 70%, #ffffff 20%)"})
    return ";".join(f"{k}:{x}" for k, x in v.items())

def esc(x): return html.escape(str(x))

class U:
    def __init__(self, units):
        self.imp = units == "imperial"
    def dist(self, m, dec=0):
        v = m / (1609.344 if self.imp else 1000); return f"{v:,.{dec}f}"
    @property
    def dl(self): return "mi" if self.imp else "km"
    def elev(self, m): return f"{m * (3.28084 if self.imp else 1):,.0f}"
    @property
    def el(self): return "ft" if self.imp else "m"
    def speed(self, mps): return f"{mps * (2.23694 if self.imp else 3.6):.1f}"
    @property
    def sl(self): return "mph" if self.imp else "km/h"
    def pace(self, sec_per_km):
        s = sec_per_km * (1.609344 if self.imp else 1); return f"{int(s // 60)}:{int(s % 60):02d}"
    @property
    def pl(self): return "/mi" if self.imp else "/km"
    def pace100(self, sec):
        s = sec * (0.9144 if self.imp else 1); return f"{int(s // 60)}:{int(s % 60):02d}"
    @property
    def p100(self): return "/100yd" if self.imp else "/100m"

def short(n):
    return f"{n/1000:.1f}k" if n >= 1000 else f"{n:,.0f}"

def hm(sec):
    return f"{sec // 3600}h {sec % 3600 // 60:02d}m"

def fdate(s):
    d = dt.date.fromisoformat(s); return f"{d.day} {calendar.month_name[d.month]} {d.year}"

def months_between(a, b):
    y, m = a.year, a.month; out = []
    while (y, m) <= (b.year, b.month):
        out.append((y, m)); m += 1
        if m > 12: y, m = y + 1, 1
    return out

def main():
    p = argparse.ArgumentParser()
    p.add_argument("stats"); p.add_argument("--out", required=True); p.add_argument("--copy")
    p.add_argument("--theme", default="strava", choices=list(THEMES), help="; ".join(f"{k}: {v['desc']}" for k, v in THEMES.items()))
    p.add_argument("--accent", help="Override the theme's accent colour, e.g. '#FC5200'"); p.add_argument("--units", default="metric", choices=["metric", "imperial"])
    p.add_argument("--handle"); p.add_argument("--title"); p.add_argument("--today", default=str(dt.date.today()))
    a = p.parse_args()
    S = json.load(open(a.stats)); C = json.load(open(a.copy)) if a.copy else {}
    u = U(a.units); A = "var(--a)"; today = dt.date.fromisoformat(a.today)

    types = list(S["types"].keys())
    one, many, where = SPORT_WORDS.get(types[0], ("activity", "activities", "in motion")) if len(types) == 1 else ("activity", "activities", "in motion")
    pace_sport = len(types) == 1 and types[0] in ("Run", "TrailRun", "Walk", "Hike", "VirtualRun")
    swim = types == ["Swim"]
    start, end = dt.date.fromisoformat(S["period_start"]), dt.date.fromisoformat(S["period_end"])
    single_year = start.year == end.year
    period = f"in {start.year}" if single_year else f"since {calendar.month_name[start.month]} {start.year}"
    n, D, E = S["count"], S["dist_m"], S["elev_m"]

    def c(sid, key, default):
        return C.get(sid, {}).get(key, default)
    def enabled(sid): return C.get(sid, {}).get("enabled", True)

    slides = []
    def slide(sid, body, extra=""):
        if not enabled(sid): return
        k = c(sid, "kicker", None)
        handle = f'<div class="handle">{esc(a.handle)}</div>' if a.handle else ""
        slides.append((sid, f'{extra}{handle}{body(k)}'))

    # 1 cover
    def cover(k):
        title = a.title or (f"My {start.year} {where}" if single_year else f"My {many}, all time")
        return (f'<div class="k">{esc(k or title)}</div>'
                f'<div class="h" style="font-size:{300 if len(u.dist(D)) > 3 else 330}px;margin-top:120px">{u.dist(D)}</div>'
                f'<div class="h" style="font-size:120px;color:{A}">{"miles" if u.imp else "kilometres"}</div>'
                f'<div class="sub" style="margin-top:60px">{c("cover", "sub", f"{n} {many} {period}.")}</div>')
    slide("cover", cover, '<div class="stripe" style="top:1180px"></div><div class="stripe" style="top:1260px;opacity:.35"></div>')

    # 2 big numbers
    def numbers(k):
        cells = [(n, many), (f"{S['moving_s']/3600:.0f}" if S['moving_s'] >= 36000 else f"{S['moving_s']/3600:.1f}", "hours moving"),
                 (u.dist(D), "kilometres" if not u.imp else "miles")]
        if swim and S["avg_speed_mps"]:
            cells.append((u.pace100(100 / S["avg_speed_mps"]), f"avg pace {u.p100}"))
        elif pace_sport and S["avg_speed_mps"]:
            cells.append((u.pace(1000 / S["avg_speed_mps"]), f"avg pace {u.pl}"))
        elif S["avg_speed_mps"]:
            cells.append((u.speed(S["avg_speed_mps"]), f"{u.sl} average"))
        if E > 0: cells.append((short(float(u.elev(E).replace(",", ""))), f"{'feet' if u.imp else 'metres'} climbed"))
        if S["calories"] > 0: cells.append((short(S["calories"]), "calories"))
        else: cells.append((S["active_days"], "active days"))
        cells = cells[:6]
        L = max(len(str(v)) for v, _ in cells); fs = 150 if L <= 5 else 124 if L <= 6 else 108
        g = "".join(f'<div class="cell"><div class="h v" style="font-size:{fs}px{";color:" + A if i == 2 else ""}">{v}</div><div class="l">{l}</div></div>' for i, (v, l) in enumerate(cells))
        return (f'<div class="k">{esc(k or "The big numbers")}</div>'
                f'<div class="h" style="font-size:96px;margin-top:50px">{c("numbers", "title", "Everything,<br>added up.")}</div>'
                f'<div class="grid4">{g}</div>')
    slide("numbers", numbers)

    # 3 climb vs Everest
    if E > 0 and types != ["Swim"]:
        r = S["everest_ratio"]
        mtn = "M0 600 L170 330 L230 370 L330 30 L400 180 L460 140 L600 600Z"
        def mountain(x, frac, label, idx):
            top = 600 - int(600 * max(0, min(1, frac)))
            return (f'<g transform="translate({x},0)"><clipPath id="c{idx}"><rect x="0" y="{top}" width="600" height="{600-top}"/></clipPath>'
                    f'<path d="{mtn}" style="fill:var(--off)"/><path d="{mtn}" style="fill:{A}" clip-path="url(#c{idx})"/>'
                    f'<text x="300" y="660" text-anchor="middle" style="fill:var(--mut)" font-size="34" font-weight="700" font-family="Inter">{label}</text></g>')
        if r >= 1:
            full = int(r); rest = r - full
            parts = [mountain(0, 1, "8,849 m · done" if full == 1 else f"{full}x Everest · done", 0),
                     mountain(640, rest, f"{int(rest*100)}% of the next", 1)]
            svg = f'<svg viewBox="0 0 1240 700" width="888" height="501">{"".join(parts)}</svg>'
            line = f"That's Everest <b>{r:.2f} times</b>."
        else:
            svg = f'<svg viewBox="0 0 600 700" width="620" height="723">{mountain(0, r, f"{int(r*100)}% of 8,849 m", 0)}</svg>'
            line = f"That's <b>{int(r*100)}%</b> of the way up Everest."
        slide("climb", lambda k: (f'<div class="k">{esc(k or "Up, up, up")}</div>'
            f'<div class="h" style="font-size:{240 if len(u.elev(E)) <= 6 else 190}px;margin-top:80px">{u.elev(E)}<span style="font-size:110px;color:var(--mut)"> {u.el}</span></div>'
            f'<div class="sub">{c("climb", "sub", "climbed in total. " + line)}</div>'
            f'<div style="margin-top:auto;display:flex;justify-content:center">{svg}</div>'))

    # 4 months
    ms = {m["ym"]: m for m in S["months"]}
    mlist = months_between(start.replace(day=1), max(end, today if today.year == end.year or not single_year else end))
    if single_year: mlist = [(start.year, m) for m in range(1, 13)]
    if len(mlist) > 24: mlist = mlist[-24:]
    if len(S["months"]) >= 2:
        best = max(S["months"], key=lambda m: m["dist_m"])
        mx = best["dist_m"] or 1; bw = max(18, min(52, int(800 / len(mlist))))
        bars = ""
        for y, m in mlist:
            v = ms.get(f"{y}-{m:02d}"); dm = v["dist_m"] if v else 0
            col = A if v is best else ("var(--bar)" if dm else "var(--bar0)")
            lab = f'<div class="bv">{u.dist(dm)}</div>' if dm and len(mlist) <= 16 else ""
            bars += f'<div class="bc">{lab}<div class="b" style="width:{bw}px;height:{int(dm/mx*600) if dm else 6}px;background:{col}"></div><div class="bm">{calendar.month_abbr[m][0]}</div></div>'
        by, bm = map(int, best["ym"].split("-"))
        bname = calendar.month_name[bm] + ("" if single_year else f" {by}")
        axis = "" if single_year else f'<div class="axis"><span>{calendar.month_abbr[mlist[0][1]].upper()} {mlist[0][0]}</span><span>{calendar.month_abbr[mlist[-1][1]].upper()} {mlist[-1][0]}</span></div>'
        slide("months", lambda k: (f'<div class="k">{esc(k or "Month by month")}</div>'
            f'<div class="h t">{c("months", "title", f"{bname}<br><em>was the one.</em>")}</div>'
            f'<div class="sub">{c("months", "sub", f"{u.dist(best["dist_m"])} {u.dl} in {best["n"]} {many if best["n"] != 1 else one}. The biggest month.")}</div>'
            f'<div class="bars">{bars}</div>{axis}'))

    # 5 calendar
    dates = set(S["dates"])
    cal_months = [(start.year, m) for m in range(1, 13)] if single_year else months_between(start.replace(day=1), max(end, today))
    if len(cal_months) > 24: cal_months = cal_months[-24:]
    rows = len(cal_months); dot = 22 if rows <= 16 else 18; gap = max(6, min(20, int(1000 / rows) - dot))
    grid = ""
    for y, m in cal_months:
        row = f'<div class="gm">{calendar.month_abbr[m]}{"" if single_year else " ’" + str(y)[2:]}</div>'
        for dd in range(1, 32):
            try: day = dt.date(y, m, dd)
            except ValueError: row += f'<i class="x" style="width:{dot}px;height:{dot}px"></i>'; continue
            cls = "on" if str(day) in dates else ("fut" if day > today else "")
            row += f'<i class="{cls}" style="width:{dot}px;height:{dot}px"></i>'
        grid += f'<div class="gr" style="margin-bottom:{gap}px">{row}</div>'
    slide("calendar", lambda k: (f'<div class="k">{esc(k or "Every day out there")}</div>'
        f'<div class="h t">{c("calendar", "title", f"{S["active_days"]} days<br><em>out there.</em>")}</div>'
        f'<div class="sub" style="margin-bottom:60px">{c("calendar", "sub", f"First {one} {fdate(S["first"]["date"])}. Most recent {fdate(S["last"]["date"])}.")}</div>'
        f'<div>{grid}</div>'))

    # 6 year vs year (last two years)
    yrs = sorted(S["years"].keys(), key=int)
    if len(yrs) >= 2:
        y1, y2 = yrs[-2], yrs[-1]; Y1, Y2 = S["years"][y1], S["years"][y2]
        rws = [(many.capitalize(), Y1["n"], Y2["n"]), (u.dl.capitalize(), u.dist(Y1["dist_m"]), u.dist(Y2["dist_m"]))]
        if E > 0: rws.append(("Climb", short(float(u.elev(Y1["elev_m"]).replace(",", ""))), short(float(u.elev(Y2["elev_m"]).replace(",", "")))))
        rws.append(("Hours", round(Y1["moving_s"] / 3600), round(Y2["moving_s"] / 3600)))
        cells = "".join(f'<div>{l}</div><div class="h">{x}</div><div class="h">{y}</div>' for l, x, y in rws)
        slide("years", lambda k: (f'<div class="k">{esc(k or "Year vs year")}</div>'
            f'<div class="h t">{c("years", "title", f"{y1} vs<br><em>{y2}.</em>")}</div>'
            f'<div class="yy"><div style="border:0"></div><div class="h" style="font-size:72px;border:0">{y1}</div><div class="h" style="font-size:72px;border:0;color:{A}">{y2}</div>{cells}</div>'
            f'<div class="sub" style="font-size:36px">{c("years", "sub", "")}</div>'))

    # 7 places
    pls = [p_ for p_ in S.get("places", []) if p_["name"]]
    if len(pls) >= 2:
        pmax = pls[0]["dist_m"] or 1
        blocks = "".join(
            f'<div class="pl"><div class="row"><span class="n">{esc(p_["name"])}</span><span class="h" style="font-size:120px">{u.dist(p_["dist_m"])}<span style="font-size:50px;color:var(--mut)"> {u.dl}</span></span></div>'
            f'<div class="bar" style="width:{max(4, p_["dist_m"]/pmax*100):.0f}%;background:{A if i == 0 else "var(--bar)"}"></div>'
            f'<div class="d">{p_["n"]} {many if p_["n"] != 1 else one}{f" · {u.elev(p_["elev_m"])} {u.el} climbed" if E > 0 else ""}</div></div>'
            for i, p_ in enumerate(pls[:4]))
        slide("places", lambda k: (f'<div class="k">{esc(k or f"{len(pls)} places")}</div>'
            f'<div class="h t">{c("places", "title", f"{esc(pls[0]["name"])},<br><em>{esc(pls[1]["name"])}.</em>")}</div>{blocks}'))

    # 8 records
    recs = []
    if "longest" in S: recs.append((u.dist(S["longest"]["dist_m"], 1), u.dl, f"Longest {one} · {esc(S['longest']['name'])}, {fdate(S['longest']['date'])}", S["longest"]))
    if "biggest_climb" in S and E > 0: recs.append((u.elev(S["biggest_climb"]["elev_m"]), u.el, f"Biggest climb · {esc(S['biggest_climb']['name'])}, {fdate(S['biggest_climb']['date'])}", S["biggest_climb"]))
    if swim and "fastest_swim" in S: recs.append((u.pace100(S["fastest_swim"]["sec_per_100m"]), u.p100, f"Fastest pace · {esc(S['fastest_swim']['name'])}, {fdate(S['fastest_swim']['date'])}", S["fastest_swim"]))
    elif pace_sport and types[0] not in ("Hike", "Walk") and "fastest_pace" in S: recs.append((u.pace(S["fastest_pace"]["sec_per_km"]), u.pl, f"Fastest pace · {esc(S['fastest_pace']['name'])}, {fdate(S['fastest_pace']['date'])}", S["fastest_pace"]))
    elif "top_speed" in S and not pace_sport and not C.get("records", {}).get("hide_top_speed"): recs.append((S["top_speed"]["kmh"] if not u.imp else f"{S['top_speed']['kmh']/1.609344:.1f}", u.sl, f"Top speed · {esc(S['top_speed']['name'])}, {fdate(S['top_speed']['date'])}", S["top_speed"]))
    recs.append((hm(S["longest_time"]["moving_s"]).replace(" ", "&nbsp;"), "", f"Longest time moving · {esc(S['longest_time']['name'])}, {fdate(S['longest_time']['date'])}", S["longest_time"]))
    recs = recs[:3]
    same = len({(r[3]["name"], r[3]["date"]) for r in recs}) == 1 and len(recs) > 1
    if same:
        r0 = recs[0][3]
        title_default = f"{esc(r0['name'])}<br><em>{fdate(r0['date'])}.</em>"
        recs = [(v, un, d.split(" · ")[0], x) for v, un, d, x in recs]
    else:
        title_default = "The best bits."
    rb = "".join(f'<div class="rec"><div class="h v"{" style=color:" + A if i == 0 else ""}>{v}<span class="u"> {un}</span></div><div class="d">{d}</div></div>' for i, (v, un, d, _) in enumerate(recs))
    slide("records", lambda k: (f'<div class="k">{esc(k or ("Best day out" if same else "Personal records"))}</div>'
        f'<div class="h t" style="margin-bottom:60px">{c("records", "title", title_default)}</div>{rb}'))

    # 9 style: time of day + weekday
    tod = S["time_of_day"]; top = max(tod, key=tod.get); label = top.split(" ")[0]
    names = {"morning": "early bird", "midday": "lunch-break legend", "evening": {"ride": "evening rider", "run": "evening runner", "swim": "evening swimmer"}.get(one, "evening regular"), "night": "night owl"}
    wk = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]; W = S["weekday"]; wm = max(W.values())
    favs = [w for w in wk if W.get(w, 0) == wm]
    wb = "".join(f'<div class="wr"><span>{w[:3]}</span><div class="wb" style="width:{max(8, W.get(w,0)/wm*640)}px;background:{A if W.get(w,0) == wm else "var(--bar)"}"></div><b>{W.get(w,0)}</b></div>' for w in wk)
    fav_txt = " and ".join(favs[:2])
    slide("style", lambda k: (f'<div class="k">{esc(k or "Your style")}</div>'
        f'<div class="h" style="font-size:120px;margin-top:50px">{c("style", "title", f"Certified<br><em>{names[label]}.</em>")}</div>'
        f'<div class="sub">{c("style", "sub", f"{tod[top]} of {n} {many} were in the {label}. Favourite day{"s" if len(favs) > 1 else ""}: <b>{fav_txt}</b>.")}</div>'
        f'<div style="margin-top:auto">{wb}</div>'))

    # 10 sports mix (multi-sport only)
    if len(S["by_type"]) >= 2:
        tm = S["by_type"][0]["moving_s"] or 1
        rows_ = "".join(f'<div class="pl" style="margin-top:60px"><div class="row"><span class="n">{esc(t["type"])}</span><span class="h" style="font-size:96px">{round(t["moving_s"]/3600)}<span style="font-size:44px;color:var(--mut)"> h</span></span></div>'
                        f'<div class="bar" style="width:{max(4, t["moving_s"]/tm*100):.0f}%;background:{A if i == 0 else "var(--bar)"}"></div><div class="d">{t["n"]} sessions · {u.dist(t["dist_m"])} {u.dl}</div></div>'
                        for i, t in enumerate(S["by_type"][:5]))
        slide("sports", lambda k: (f'<div class="k">{esc(k or "The mix")}</div>'
            f'<div class="h t">{c("sports", "title", f"Mostly<br><em>{esc(S["by_type"][0]["type"])}.</em>")}</div>{rows_}'))

    # 11 wrap
    nxt = next(x for x in [100, 250, 500, 1000, 1500, 2000, 3000, 5000, 7500, 10000, 15000, 20000, 50000, 10**9] if x > D / (1609.344 if u.imp else 1000))
    slide("wrap", lambda k: (f'<div style="margin-top:auto"><div class="k">{esc(k or "That's a wrap")}</div>'
        f'<div class="h" style="font-size:150px;margin-top:40px">{c("wrap", "title", f"{n} {many}.<br>{u.dist(D)} {u.dl}.<br><em>Next stop:<br>{nxt:,}.</em>")}</div></div>'
        f'<div style="height:120px"></div>'),
        '<div class="stripe" style="top:420px"></div><div class="stripe" style="top:500px;opacity:.35"></div>')

    body = "".join(f'<section class="s" id="s{i+1}" data-slide="{sid}">{h}</section>' for i, (sid, h) in enumerate(slides))
    open(a.out, "w").write(f'<!doctype html><html><head><meta charset="utf-8"><style>:root{{{theme_vars(a.theme, a.accent)}}}{CSS}</style></head><body>{body}</body></html>')
    print(f"{len(slides)} slides: " + ", ".join(s for s, _ in slides))

if __name__ == "__main__":
    main()
