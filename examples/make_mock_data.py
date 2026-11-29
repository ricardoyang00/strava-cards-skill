#!/usr/bin/env python3
"""Generate a fake Strava activities.csv for a made-up athlete.

All data is random (seeded, so it is reproducible) and belongs to no one.
Only the columns the scripts read are included, with the same names and
duplicate-column layout as a real Strava bulk export.

Usage: python make_mock_data.py PERSONA OUT.csv
Personas: cyclist, runner, swimmer, hiker, multisport
"""
import csv, datetime as dt, random, sys

HEADER = ["Activity ID", "Activity Date", "Activity Name", "Activity Type", "Elapsed Time", "Distance",
          "Max Heart Rate", "Elapsed Time", "Moving Time", "Distance", "Max Speed", "Elevation Gain",
          "Max Heart Rate", "Calories"]

NAMES = {
    "Run": ["Morning Run", "Lunch Run", "Evening Run", "Tempo Tuesday", "Hill repeats", "Rainy 10k",
            "Recovery jog", "Park loop", "Sunrise miles", "Track night", "Bridge to bridge"],
    "Ride": ["Morning Ride", "Evening Ride", "Coffee ride", "Coastal loop", "Gravel adventure",
             "Commute home", "Hill climb practice", "Bakery run", "Sunset spin"],
    "Swim": ["Pool swim", "Early laps", "Lunch laps", "Lake swim", "Open water", "Technique drills"],
    "Hike": ["Ridge walk", "Forest trail", "Summit push", "Waterfall loop", "Coastal path", "Misty peaks"],
}

def fmt(when): return when.strftime("%b ") + str(when.day) + when.strftime(", %Y, ") + str(int(when.strftime("%I"))) + when.strftime(":%M:%S %p")

def act(typ, day, rnd, boost=1.0):
    """Return (name, dist_m, moving_s, elev_m, maxspd_mps, hr, cal) for one activity."""
    if typ == "Run":
        km = rnd.choice([5, 5, 6, 8, 10, 10, 12]) * rnd.uniform(0.9, 1.15)
        if day.weekday() == 6: km = rnd.uniform(14, 22) * boost
        pace = rnd.uniform(285, 345) / boost ** 0.3
        return rnd.choice(NAMES["Run"]), km * 1000, km * pace, km * rnd.uniform(4, 14), 1000 / pace * rnd.uniform(1.25, 1.5), rnd.randint(165, 192), km * 68
    if typ == "Ride":
        km = rnd.uniform(20, 55) * boost
        if day.weekday() in (5, 6): km = rnd.uniform(50, 110) * boost
        spd = rnd.uniform(23, 29) / 3.6
        return rnd.choice(NAMES["Ride"]), km * 1000, km * 1000 / spd, km * rnd.uniform(6, 16), spd * rnd.uniform(1.8, 2.3), rnd.randint(160, 186), km * 26
    if typ == "Swim":
        m = rnd.choice([1500, 2000, 2000, 2500, 3000, 3200]); p100 = rnd.uniform(105, 135) / boost ** 0.2
        return rnd.choice(NAMES["Swim"]), m, m / 100 * p100, 0, 100 / p100 * 1.3, "", m / 1000 * 250
    if typ == "Hike":
        km = rnd.uniform(6, 16) * boost; pace = rnd.uniform(650, 900)
        return rnd.choice(NAMES["Hike"]), km * 1000, km * pace, km * rnd.uniform(25, 60), 1000 / pace * 1.6, rnd.randint(140, 170), km * 75

PERSONAS = {
    # name: (seed, start, end, {type: weekly probability per day}, special days)
    "cyclist":    (11, dt.date(2026, 1, 1), dt.date(2026, 11, 22), {"Ride": 0.42}),
    "runner":     (7,  dt.date(2026, 1, 1), dt.date(2026, 11, 22), {"Run": 0.5}),
    "swimmer":    (3,  dt.date(2026, 1, 1), dt.date(2026, 11, 22), {"Swim": 0.45}),
    "hiker":      (5,  dt.date(2024, 4, 1), dt.date(2026, 11, 22), {"Hike": 0.09}),
    "multisport": (9,  dt.date(2025, 3, 1), dt.date(2026, 11, 22), {"Run": 0.3, "Ride": 0.1, "Swim": 0.06}),
}

def generate(persona):
    seed, start, end, mix = PERSONAS[persona]
    rnd = random.Random(seed); rows = []; i = 0; day = start
    while day <= end:
        winter = day.month in (12, 1, 2)
        trip = dt.date(2026, 7, 10) <= day <= dt.date(2026, 7, 31)
        boost = 1 + (day - start).days / 1400
        r = rnd.random(); acc = 0; typ = None
        for t, p in mix.items():
            p = p * (0.6 if winter and t in ("Ride", "Hike") else 1) * (1.8 if t == "Hike" and day.weekday() >= 5 else 1)
            acc += p
            if r < acc: typ = t; break
        forced = {"runner": (dt.date(2026, 4, 19), "Run"), "cyclist": (dt.date(2026, 6, 13), "Ride"),
                  "hiker": (dt.date(2025, 8, 16), "Hike"), "swimmer": (dt.date(2026, 8, 2), "Swim")}.get(persona)
        if forced and forced[0] == day: typ = forced[1]
        if typ:
            hour = rnd.choice([6, 7, 7, 12, 18, 18, 19, 19, 20] if typ != "Hike" else [8, 9, 9, 10])
            if typ == "Swim": hour = rnd.choice([6, 6, 7, 12, 13, 19])
            when = dt.datetime(day.year, day.month, day.day, hour, rnd.randint(0, 59), rnd.randint(0, 59))
            name, dist, moving, elev, maxspd, hr, cal = act(typ, day, rnd, boost)
            if persona == "runner" and day == dt.date(2026, 4, 19):
                name, dist, moving, elev = "Spring Marathon", 42195, 42.195 * 262, 180
            if persona == "cyclist" and day == dt.date(2026, 6, 13):
                name, dist, moving, elev = "Gran Fondo day", 162400, 162400 / (26.5 / 3.6), 2650
            if persona == "hiker" and day == dt.date(2025, 8, 16):
                name, dist, moving, elev = "Three Peaks Challenge", 38600, 38600 * 0.85, 3120
            if persona == "swimmer" and day == dt.date(2026, 8, 2):
                name, dist, moving = "Lake crossing 5k", 5000, 50 * 112
            if trip: elev *= 0.4
            elapsed = int(moving * rnd.uniform(1.0, 1.15))
            rows.append([str(10_000_000 + i), fmt(when), name, typ, elapsed, f"{dist/1000:.2f}", hr,
                         float(elapsed), float(int(moving)), round(dist, 1), round(maxspd, 2), round(elev, 1),
                         float(hr) if hr else "", float(round(cal))])
            i += 1
        day += dt.timedelta(days=1)
    if len(rows) > 40 and persona in ("cyclist", "runner", "multisport"):
        rows[40][10] = 24.9   # one GPS spike, so the outlier filter has something to catch
    rows.reverse()            # real exports are newest first
    return rows

def main():
    if len(sys.argv) != 3 or sys.argv[1] not in PERSONAS:
        sys.exit(__doc__)
    rows = generate(sys.argv[1])
    with open(sys.argv[2], "w", newline="") as f:
        w = csv.writer(f); w.writerow(HEADER); w.writerows(rows)
    print(f"{len(rows)} mock {sys.argv[1]} activities -> {sys.argv[2]}")

if __name__ == "__main__":
    main()
