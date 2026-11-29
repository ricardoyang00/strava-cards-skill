#!/usr/bin/env python3
"""Compute recap statistics from a Strava bulk-export activities.csv.

Usage examples:
  python stats.py activities.csv --out stats.json --year 2026 --sport Ride
  python stats.py activities.csv --out stats.json --sport Run --tz 1
  python stats.py activities.csv --out stats.json --sport all \
      --tz-range 2026-07-16 2026-08-18 8 --place 2026-07-16 2026-08-18 "China"

Notes on the export format (verified against real exports):
  * Several column names repeat. pandas renames the second copy with a ".1"
    suffix. "Distance" is in display units (km or mi), "Distance.1" is metres.
    This script always uses "Distance.1".
  * Speeds are m/s, elevation is metres, times are seconds.
  * "Activity Date" is UTC. Use --tz / --tz-range to convert to local time.
"""
import argparse, json, sys
import pandas as pd

def num(df, col):
    return pd.to_numeric(df[col], errors="coerce") if col in df.columns else pd.Series(float("nan"), index=df.index)

# Sanity caps for outlier records (GPS spikes, sensor glitches).
MAX_SPEED_KMH = {"Ride": 75, "VirtualRide": 75, "EBikeRide": 60, "Run": 30, "Walk": 12, "Hike": 12, "Swim": 10}
MAX_HR = 220

def main():
    p = argparse.ArgumentParser()
    p.add_argument("csv"); p.add_argument("--out", required=True)
    p.add_argument("--year", type=int); p.add_argument("--from", dest="start"); p.add_argument("--to", dest="end")
    p.add_argument("--sport", default="all", help="Activity Type (Ride, Run, Swim, Walk, Hike, ...), comma list, or 'all'")
    p.add_argument("--tz", type=float, default=0, help="Default UTC offset in hours for local time")
    p.add_argument("--tz-range", nargs=3, action="append", default=[], metavar=("FROM", "TO", "OFFSET"),
                   help="Override UTC offset for activities between two dates (inclusive)")
    p.add_argument("--place", nargs=3, action="append", default=[], metavar=("FROM", "TO", "NAME"),
                   help="Label activities in a date range with a place name")
    p.add_argument("--default-place", default=None, help="Place name for activities not covered by --place")
    p.add_argument("--min-km", type=float, default=0.1, help="Drop activities shorter than this (false starts)")
    a = p.parse_args()

    df = pd.read_csv(a.csv, dtype=str)
    d = pd.DataFrame({
        "id": df.get("Activity ID"),
        "date": pd.to_datetime(df["Activity Date"], format="%b %d, %Y, %I:%M:%S %p", errors="coerce"),
        "name": df["Activity Name"].fillna(""),
        "type": df["Activity Type"].fillna("Other"),
        "dist": num(df, "Distance.1"),
        "moving": num(df, "Moving Time"),
        "elapsed": num(df, "Elapsed Time.1") if "Elapsed Time.1" in df.columns else num(df, "Elapsed Time"),
        "maxspd": num(df, "Max Speed"),
        "elev": num(df, "Elevation Gain"),
        "cal": num(df, "Calories"),
        "maxhr": num(df, "Max Heart Rate.1") if "Max Heart Rate.1" in df.columns else num(df, "Max Heart Rate"),
    }).dropna(subset=["date"])
    d["moving"] = d["moving"].fillna(d["elapsed"])

    if a.sport != "all":
        wanted = [s.strip() for s in a.sport.split(",")]
        d = d[d["type"].isin(wanted)]
    d = d[(d["dist"].fillna(0) >= a.min_km * 1000) | (d["type"] == "Swim") & (d["dist"].fillna(0) > 0) | d["dist"].isna()]

    off = pd.Series(a.tz, index=d.index)
    for f, t, o in a.tz_range:
        m = (d["date"] >= pd.Timestamp(f)) & (d["date"] < pd.Timestamp(t) + pd.Timedelta(days=1))
        off[m] = float(o)
    d["local"] = d["date"] + pd.to_timedelta(off, unit="h")

    if a.year:
        d = d[d["local"].dt.year == a.year]
    if a.start:
        d = d[d["local"] >= pd.Timestamp(a.start)]
    if a.end:
        d = d[d["local"] < pd.Timestamp(a.end) + pd.Timedelta(days=1)]
    d = d.sort_values("local")
    if d.empty:
        sys.exit("No activities match the filters.")

    d["place"] = a.default_place
    for f, t, n in a.place:
        m = (d["local"] >= pd.Timestamp(f)) & (d["local"] < pd.Timestamp(t) + pd.Timedelta(days=1))
        d.loc[m, "place"] = n

    def rec(row, **extra):
        r = {"name": row["name"], "date": str(row["local"].date()), "type": row["type"],
             "dist_m": round(float(row["dist"] or 0), 1), "moving_s": int(row["moving"] or 0),
             "elev_m": round(float(row["elev"] or 0))}
        r.update(extra); return r

    S = {}
    S["sport"] = a.sport
    S["types"] = d["type"].value_counts().to_dict()
    S["count"] = int(len(d))
    S["dist_m"] = round(float(d["dist"].sum()), 1)
    S["moving_s"] = int(d["moving"].sum())
    S["elev_m"] = round(float(d["elev"].sum()))
    S["calories"] = round(float(d["cal"].sum()))
    S["active_days"] = int(d["local"].dt.date.nunique())
    S["avg_speed_mps"] = round(S["dist_m"] / S["moving_s"], 3) if S["moving_s"] else None
    S["first"] = rec(d.iloc[0]); S["last"] = rec(d.iloc[-1])
    S["period_start"] = str(d["local"].min().date()); S["period_end"] = str(d["local"].max().date())

    has_dist = d["dist"].fillna(0) > 0
    if has_dist.any():
        S["longest"] = rec(d.loc[d.loc[has_dist, "dist"].idxmax()])
    S["longest_time"] = rec(d.loc[d["moving"].idxmax()])
    if d["elev"].fillna(0).max() > 0:
        S["biggest_climb"] = rec(d.loc[d["elev"].idxmax()])

    # Top speed with outlier filter; report what was dropped so the agent can tell the user.
    caps = d["type"].map(lambda t: MAX_SPEED_KMH.get(t, 75)) / 3.6
    ok = d["maxspd"] <= caps
    S["top_speed_dropped"] = [rec(r, kmh=round(r["maxspd"] * 3.6, 1)) for _, r in d[~ok & d["maxspd"].notna()].iterrows()]
    if ok.any():
        r = d.loc[d.loc[ok, "maxspd"].idxmax()]; S["top_speed"] = rec(r, kmh=round(r["maxspd"] * 3.6, 1))

    # Fastest average pace over a meaningful distance (runs/walks/hikes).
    pace_ok = has_dist & (d["dist"] >= 3000) & d["type"].isin(["Run", "Walk", "Hike", "TrailRun", "VirtualRun"])
    if pace_ok.any():
        sp = d["dist"] / d["moving"]
        r = d.loc[sp[pace_ok].idxmax()]; S["fastest_pace"] = rec(r, sec_per_km=round(r["moving"] / (r["dist"] / 1000)))

    swim_ok = (d["type"] == "Swim") & (d["dist"] >= 1000) & (d["moving"] > 0)
    if swim_ok.any():
        sp = d["dist"] / d["moving"]
        r = d.loc[sp[swim_ok].idxmax()]; S["fastest_swim"] = rec(r, sec_per_100m=round(r["moving"] / (r["dist"] / 100)))

    hr = d["maxhr"][(d["maxhr"] > 0) & (d["maxhr"] <= MAX_HR)]
    S["max_hr"] = int(hr.max()) if len(hr) else None
    S["max_hr_dropped"] = int(((d["maxhr"] > MAX_HR)).sum())

    ym = d.groupby(d["local"].dt.to_period("M"))
    S["months"] = [{"ym": str(k), "dist_m": round(float(g["dist"].sum()), 1), "n": int(len(g)),
                    "elev_m": round(float(g["elev"].sum())), "moving_s": int(g["moving"].sum())} for k, g in ym]
    S["years"] = {int(k): {"dist_m": round(float(g["dist"].sum()), 1), "n": int(len(g)),
                           "elev_m": round(float(g["elev"].sum())), "moving_s": int(g["moving"].sum())}
                  for k, g in d.groupby(d["local"].dt.year)}
    S["weekday"] = {k: int(v) for k, v in d["local"].dt.day_name().value_counts().items()}
    S["hours"] = {int(k): int(v) for k, v in d["local"].dt.hour.value_counts().sort_index().items()}
    h = d["local"].dt.hour
    S["time_of_day"] = {"morning (5-11)": int(((h >= 5) & (h < 11)).sum()), "midday (11-17)": int(((h >= 11) & (h < 17)).sum()),
                        "evening (17-22)": int(((h >= 17) & (h < 22)).sum()), "night (22-5)": int(((h >= 22) | (h < 5)).sum())}
    S["dates"] = sorted({str(x) for x in d["local"].dt.date})
    if d["place"].notna().any():
        S["places"] = [{"name": k, "n": int(len(g)), "dist_m": round(float(g["dist"].sum()), 1), "elev_m": round(float(g["elev"].sum()))}
                       for k, g in d.groupby("place")]
        S["places"].sort(key=lambda x: -x["dist_m"])
    S["by_type"] = [{"type": k, "n": int(len(g)), "dist_m": round(float(g["dist"].sum()), 1), "moving_s": int(g["moving"].sum())}
                    for k, g in d.groupby("type")]
    S["by_type"].sort(key=lambda x: -x["moving_s"])
    S["everest_ratio"] = round(S["elev_m"] / 8849, 3)

    json.dump(S, open(a.out, "w"), ensure_ascii=False, indent=1, default=float)
    print(json.dumps({k: S[k] for k in ["count", "dist_m", "moving_s", "elev_m", "active_days", "period_start", "period_end", "types"]}, ensure_ascii=False))
    if S["top_speed_dropped"]:
        print(f"note: dropped {len(S['top_speed_dropped'])} top-speed outlier(s)", file=sys.stderr)
    if S["max_hr_dropped"]:
        print(f"note: ignored {S['max_hr_dropped']} max-HR value(s) above {MAX_HR}", file=sys.stderr)

if __name__ == "__main__":
    main()
