---
name: strava-cards
description: Turn a Strava activities.csv export into Instagram story cards (1080x1920 PNGs) for any sport and period. Use for a Strava year in review, all-time recap, or shareable activity stats.
---

# Strava cards

Dark, bold 1080x1920 story cards from someone's Strava data, for any activity type and any period. See `examples/` for five mock athletes.

The pipeline is three scripts in `scripts/`:

1. `stats.py` reads `activities.csv` and writes `stats.json`
2. `build_slides.py` turns `stats.json` (plus optional copy overrides) into `slides.html`
3. `render.py` screenshots each slide to a PNG and can composite a logo

Setup (do this yourself, the person should not have to): check for Python 3.12+, `pandas`, `Pillow` and `playwright`, and install what is missing with `pip install -r requirements.txt` from this skill's folder. Rendering needs a Chromium: pass `--chrome` to an existing Chrome or Chromium if there is one, otherwise run `playwright install chromium`. Inter / Inter Display fonts look best; install Noto Sans CJK if activity names use Chinese, Japanese or Korean.

## Workflow

### 1. Get the data

Ask for one of these, in order of preference:

- **Strava bulk export.** On strava.com: Settings > My Account > Download or Delete Your Account > Request your archive. Strava emails a zip; the file needed is `activities.csv` at the root of it.
- **A Strava connector or API** if the environment has one. Fetch the activities and write them to a CSV with the same column names as the export (`Activity Date`, `Activity Name`, `Activity Type`, `Distance.1` in metres, `Moving Time`, `Elapsed Time`, `Max Speed` in m/s, `Elevation Gain`, `Calories`, `Max Heart Rate`), then use the scripts unchanged.

Then settle, asking only for what is missing:

- **Period:** a calendar year (`--year`), all time (no flag), or a range (`--from` / `--to`)
- **Sport:** one Activity Type (`Ride`, `Run`, `Swim`, `Walk`, `Hike`, ...), a comma list, or `all`
- **Units:** metric (default) or imperial
- Optional: a theme, their name or handle, a logo file

If the person is not around to answer, make the most reasonable choice (current year, the sport they log most, metric), say which you chose, and go ahead.

### Themes

Pass `--theme NAME` to `build_slides.py`. If the person names no theme, use `strava` and do not ask.

| Theme | Look | Pick it when the person says... |
|---|---|---|
| `strava` | Default. Near-black with Strava orange. | nothing, "default", "Strava style", "orange" |
| `light` | Off-white paper with orange accent. | "light", "white", "bright", "minimal" |
| `midnight` | Deep navy with sky blue. | "blue", "navy", "dark blue", "night" |
| `forest` | Dark green with lime. | "green", "nature", "outdoors", "trail" |
| `sunset` | Dark plum with hot pink. | "pink", "purple", "warm" |
| `mono` | Pure black and white. | "black and white", "monochrome", "no colour" |

If they ask for a specific colour that no theme matches, keep the closest theme and add `--accent "#hex"`. Mention the theme you used in one line when delivering.

### 2. Know the export's traps

These are verified against real exports. Do not skip them.

- **Duplicate column names.** `Distance`, `Elapsed Time`, `Max Heart Rate`, `Relative Effort` and `Commute` each appear twice. pandas names the second copy `Distance.1` and so on. `Distance` is in display units (km or mi, inconsistent across sports); **`Distance.1` is always metres**. `stats.py` uses `Distance.1`.
- **Times are UTC.** `Activity Date` is UTC, so "evening rider" and weekday stats are wrong unless converted. Ask where they live, or infer it from activity names and context, then pass `--tz` (default offset) and `--tz-range FROM TO OFFSET` for daylight saving periods and trips abroad.
- **Outliers.** GPS spikes give silly top speeds, and chest straps give max HR above 220. `stats.py` drops speeds above a per-sport cap and HR above 220, and prints a note. Still eyeball the records: if a top speed looks implausible for the person, set `"records": {"hide_top_speed": true}` in the copy file and tell them.
- **False starts.** Activities under 0.1 km are dropped (`--min-km` to change). Mention it if anything was dropped.
- **No locations in the CSV.** There is no country or city column. If the person rode in more than one place, ask, or infer from names and elevation, and pass `--place FROM TO NAME` plus `--default-place NAME`. Say clearly that this split is your inference.

### 3. Compute the stats

```bash
python scripts/stats.py activities.csv --out stats.json --year 2026 --sport Ride --tz 1
```

Read `stats.json` before writing any copy. Useful fields: `count`, `dist_m`, `moving_s`, `elev_m`, `active_days`, `months`, `years`, `weekday`, `time_of_day`, `longest`, `biggest_climb`, `longest_time`, `top_speed`, `fastest_pace`, `places`, `by_type`, `everest_ratio`, `top_speed_dropped`.

### 4. Write the copy

`build_slides.py` has sensible default headlines, but the result is much better when you write a short `copy.json` that reflects this person's data. Keys are slide ids; each can set `kicker`, `title` (HTML; wrap the accent line in `<em>`), `sub`, or `"enabled": false`.

Slide ids, in order (a slide is skipped automatically when its data is missing):

| id | shows | appears when |
|---|---|---|
| `cover` | total distance | always |
| `numbers` | count, hours, distance, speed or pace, climb, calories | always |
| `climb` | total elevation vs Everest | elevation > 0, not swims |
| `months` | distance per month, best month highlighted | 2+ months with activity |
| `calendar` | a dot for every active day | always |
| `years` | last two years side by side | data spans 2+ years |
| `places` | distance per place | 2+ places passed |
| `records` | longest, biggest climb, fastest pace (runs, swims) or top speed (rides), longest time | always |
| `style` | time of day and weekday habits | always |
| `sports` | time per activity type | 2+ activity types |
| `wrap` | closing line with the next distance milestone | always |

Copy guidance:

- Lead with what is interesting in their numbers: a record month, a big trip, a streak, a year that beat the last one, a single ride that holds every record.
- Use activity names when they are fun (they often are). Keep non-Latin names as they are.
- Keep titles to two short lines, subs to one or two sentences. No emojis.
- Every number in the copy must come from `stats.json`. Do not round in a way that changes the story, and do not invent comparisons you have not computed.

Example `copy.json` (more in `examples/*/copy.json`):

```json
{
  "cover":   {"sub": "36 rides. Two countries.<br>One year of chasing the evening light."},
  "months":  {"title": "September<br><em>was the one.</em>"},
  "records": {"hide_top_speed": true},
  "years":   {"title": "2025 went hard.<br><em>2026 went often.</em>"}
}
```

### 5. Build and render

```bash
python scripts/build_slides.py stats.json --out slides.html --copy copy.json \
    --theme strava --units metric --handle "@name" --today 2026-11-29
python scripts/render.py slides.html --out-dir out --prefix story --contact-sheet contact.png
```

- `--today` greys out future days in the calendar. Pass the real current date.
- `--title` overrides the cover kicker (default "My 2026 on two wheels", "My runs, all time", and so on).

### 6. Logos and branding

- Do **not** draw, recreate or download a third-party logo (including Strava's) yourself. Logos are trademarked artwork.
- If the person supplies a logo file, composite it with `render.py --logo their_logo.png`. It is recoloured white and centred at the bottom. Use `--logo-mode dark-on-light` for "transparent" logos saved with a baked-in checkerboard or white background.
- Without a logo, a plain-text credit such as "Tracked on Strava" in the slide font is fine if they want one (add it via a `sub` or the `--handle` line).
- Using Strava's name or logo on public posts is subject to Strava's brand guidelines. That is the poster's call; mention it once if they ask for the logo.

### 7. Check, then deliver

- Open the contact sheet and look at every slide: text overflowing, big numbers colliding in the `numbers` grid, the calendar running into the logo area, empty or near-empty slides. Fix with copy (shorter titles), `"enabled": false`, or by adjusting the CSS in `build_slides.py`.
- Re-check each headline number against `stats.json`.
- Deliver the PNGs in order. Then tell the person, briefly: the headline totals, anything you assumed (time zones, places, dropped outliers), and one natural next tweak (handle, colours, logo, another period or sport).

## Changing the look

All styling is the `CSS` string at the top of `build_slides.py`, driven by CSS variables. Themes live in the `THEMES` dict next to it; add one there with `bg`, `fg`, `a` (accent) and a `desc`, and it becomes a valid `--theme` value. The safe area for Instagram stories is roughly the middle 1080x1420; keep key text out of the top 140px and bottom 200px, which the default padding already does.
