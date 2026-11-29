# strava-cards-skill

<p align="center"><img src="assets/hero.png" alt="strava-cards preview"></p>

An agent skill that turns your Strava export into Instagram story cards. Any sport, any period.

## Install

Clone it into your agent's skills folder. For Claude Code:

```bash
git clone https://github.com/ricardoyang00/strava-cards-skill ~/.claude/skills/strava-cards
```

That's it. The agent sets up anything else it needs.

## Use

1. Download your data from strava.com: Settings > My Account > Download or Delete Your Account > Request your archive.
2. Give your agent the `activities.csv` from the zip and ask:

> Make me a 2026 recap of my rides as Instagram stories.

You can also ask for all time, a date range, another sport, miles instead of km, a theme, or your handle on the cards.

## Themes

<p align="center"><img src="assets/themes.png" alt="themes"></p>

| Theme | Look |
|---|---|
| `strava` | Default. Near-black with Strava orange. |
| `light` | Off-white paper with orange accent. |
| `midnight` | Deep navy with sky blue. |
| `forest` | Dark green with lime. |
| `sunset` | Dark plum with hot pink. |
| `mono` | Pure black and white. |

Name one in your request ("use the midnight theme"). If you don't, you get `strava`. You can also ask for any accent colour on top of a theme.

## Examples

<table>
  <tr>
    <th>Example</th>
    <th colspan="3">Preview</th>
  </tr>
  <tr>
    <td><b>Cyclist</b><br>2026 · rides<br>metric · strava<br><a href="examples/cyclist">all 8 slides</a></td>
    <td><img src="examples/cyclist/slide_01.png" width="160"></td>
    <td><img src="examples/cyclist/slide_03.png" width="160"></td>
    <td><img src="examples/cyclist/slide_06.png" width="160"></td>
  </tr>
  <tr>
    <td><b>Runner</b><br>2026 · runs<br>metric · sunset<br><a href="examples/runner">all 8 slides</a></td>
    <td><img src="examples/runner/slide_01.png" width="160"></td>
    <td><img src="examples/runner/slide_04.png" width="160"></td>
    <td><img src="examples/runner/slide_06.png" width="160"></td>
  </tr>
  <tr>
    <td><b>Swimmer</b><br>2026 · swims<br>metric · midnight<br><a href="examples/swimmer">all 7 slides</a></td>
    <td><img src="examples/swimmer/slide_01.png" width="160"></td>
    <td><img src="examples/swimmer/slide_02.png" width="160"></td>
    <td><img src="examples/swimmer/slide_05.png" width="160"></td>
  </tr>
  <tr>
    <td><b>Hiker</b><br>all time · hikes<br>imperial · forest<br><a href="examples/hiker">all 9 slides</a></td>
    <td><img src="examples/hiker/slide_01.png" width="160"></td>
    <td><img src="examples/hiker/slide_06.png" width="160"></td>
    <td><img src="examples/hiker/slide_07.png" width="160"></td>
  </tr>
  <tr>
    <td><b>Multi-sport</b><br>all time · run, ride, swim<br>imperial · light<br><a href="examples/multisport">all 11 slides</a></td>
    <td><img src="examples/multisport/slide_01.png" width="160"></td>
    <td><img src="examples/multisport/slide_07.png" width="160"></td>
    <td><img src="examples/multisport/slide_10.png" width="160"></td>
  </tr>
</table>

All examples use mock data for made-up athletes.

## License

MIT. Not affiliated with or endorsed by Strava.
