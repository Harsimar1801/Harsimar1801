"""Build animated and still Developer Journey SVGs from the public GitHub calendar."""

from base64 import b64encode
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen
from xml.etree import ElementTree


LOGIN = "Harsimar1801"
ASSETS = Path(__file__).resolve().parents[1] / "assets"
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag != "td" or "ContributionCalendar-day" not in attrs.get("class", "").split():
            return
        day = date.fromisoformat(attrs["data-date"])
        level = int(attrs["data-level"])
        if day in self.days or not 0 <= level <= 4:
            raise ValueError("Unexpected day or contribution level.")
        self.days[day] = level


def fetch_days():
    request = Request(
        f"https://github.com/users/{LOGIN}/contributions",
        headers={"User-Agent": "profile-calendar-renderer/1.0"},
    )
    calendar = Calendar()
    with urlopen(request, timeout=25) as response:
        calendar.feed(response.read().decode("utf-8"))
    calendar.close()
    days = calendar.days
    today = datetime.now(timezone.utc).date()
    if (not 365 <= len(days) <= 372
            or (max(days) - min(days)).days + 1 != len(days)
            or abs((today - max(days)).days) > 1):
        raise ValueError("Incomplete or stale public contribution calendar.")
    return days


def motion(width):
    # Each leg lasts 20 full strides. Change direction at the exact endpoints.
    return f"""
    @media (prefers-reduced-motion: no-preference) {{
      .walker {{ animation: travel 24s linear -3s infinite; }}
      .direction {{ animation: turn 24s step-end -3s infinite; }}
      .pose {{ animation: stride 600ms step-end infinite; }}
    }}
    @keyframes travel {{
      0%, 100% {{ transform: translateX(0); }}
      50% {{ transform: translateX({width - 48}px); }}
    }}
    @keyframes turn {{
      0% {{ transform: translateY(-68px); }}
      50% {{ transform: translateY(-34px); }}
    }}
    @keyframes stride {{
      0%, 50% {{ transform: translateX(0); }}
      25% {{ transform: translateX(-24px); }}
      75% {{ transform: translateX(-48px); }}
    }}"""


def trail(width):
    """Use the town's lanterns and grass on a tiled path beneath the calendar."""
    props = []
    for x in (34, width - 67):
        props.append(f'<use href="#lamp" x="{x}" y="156"/>')
    for x in (5, 20, 69, 106, width // 2 - 6, width // 2 + 12,
              width - 140, width - 92, width - 37, width - 20):
        props.append(f'<use href="#grass" x="{x}" y="184"/>')
    return f"""<g shape-rendering="crispEdges">
    <rect y="135" width="{width}" height="63" fill="url(#dusk)"/>
    <rect y="152" width="{width}" height="46" fill="url(#ridge)"/>
    <rect y="169" width="{width}" height="29" fill="url(#grove)"/>
    <rect y="198" width="{width}" height="19" fill="url(#stone)"/>
    {"".join(props)}
  </g>"""


def render(days, animated):
    first, last = min(days), max(days)
    sunday = first - timedelta(days=(first.weekday() + 1) % 7)
    weeks = (last - sunday).days // 7 + 1
    width = weeks * 14 - 2
    labels = []
    cells = []
    for day, level in sorted(days.items()):
        column, row = divmod((day - sunday).days, 7)
        x, y = column * 14, 24 + row * 14
        if day.day == 1 and column < weeks - 2:
            labels.append(f'<text x="{x}" y="15">{MONTHS[day.month - 1]}</text>')
        cells.append(f'<use href="#day" x="{x}" y="{y}" class="l{level}"/>')

    atlas = b64encode((ASSETS / "source" / "player-atlas.png").read_bytes()).decode("ascii")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width + 36} 280"
     width="{width + 36}" height="280" role="img" aria-labelledby="title desc">
  <title id="title">Developer Journey · {LOGIN}</title>
  <desc id="desc">Public GitHub contributions from {first} to {last}, Sunday to Saturday.
  Each square shows GitHub's activity level for one day. The portfolio character stands below the calendar.</desc>
  <style>
    text {{ font: 14px system-ui, sans-serif; fill: #c0cbd2; }}
    .caption {{ font-size: 16px; font-weight: 600; fill: #f4ebd6; }}
    @media (max-width: 560px) {{
      .months text {{ font-size: 21px; }}
      .months text:nth-child(even) {{ display: none; }}
      .caption {{ font-size: 25px; }}
      .legend text {{ font-size: 21px; }}
    }}
    .l0 {{ fill: #1b3044; }} .l1 {{ fill: #315985; }} .l2 {{ fill: #478aca; }}
    .l3 {{ fill: #7198dc; }} .l4 {{ fill: #a6d5f5; }}
    .walker {{ transform: translateX({(width - 48) // 4}px); }}
    .direction {{ transform: translateY(-68px); }}
    image {{ image-rendering: pixelated; }}{motion(width) if animated else ""}
  </style>
  <defs>
    <rect id="day" width="12" height="12" rx="1"/>
    <clipPath id="frame"><rect width="24" height="34"/></clipPath>
    <linearGradient id="dusk" x2="0" y2="1">
      <stop stop-color="#0b1422"/><stop offset="1" stop-color="#243e58"/>
    </linearGradient>
    <pattern id="ridge" width="182" height="46" patternUnits="userSpaceOnUse" y="152">
      <path fill="#1a3046" d="M0 40V26h12v-6h10v-4h9v-4h14V7h16v6h10v5h14v4h18v6h16v-5h17v-6h15v-5h15v7h8v7h8v20H0Z"/>
      <path fill="#7795aa" d="M6 8h2v2H6zM105 13h2v2h-2zM142 3h2v2h-2z"/>
    </pattern>
    <pattern id="grove" width="118" height="29" patternUnits="userSpaceOnUse" y="169">
      <path fill="#102234" d="M0 16h8v-6h6V6h7V3h6v5h7v6h5v6h9v-5h6V9h10v3h6v4h9v4h9v-4h6v-6h8V7h7v4h4v5h5v13H0Z"/>
    </pattern>
    <pattern id="stone" width="80" height="19" patternUnits="userSpaceOnUse" y="198">
      <path fill="#091522" d="M0 0h80v19H0z"/>
      <path fill="#334759" d="M0 0h34v9H0zM36 0h42v9H36zM0 11h14v7H0zM16 11h32v7H16zM50 11h30v7H50z"/>
      <path fill="#526b80" d="M0 4h30v3H0zM36 4h41v3H36zM18 11h16v2H18zM58 11h20v2H58z"/>
      <path fill="#72958a" d="M0 0h34v3H0zM36 0h42v3H36z"/>
      <path fill="#91c2bf" d="M4 0h12v2H4zM54 0h22v2H54z"/>
    </pattern>
    <g id="lamp">
      <path fill="#091522" d="M15 12h3v28h-3zM10 7h13v15H10z"/>
      <path fill="#93807a" d="M16 15h1v22h-1z"/>
      <path fill="#55506a" d="M11 39h11v3H11zM9 6h15v3H9z"/>
      <path fill="#b47c4f" d="M12 8h9v11h-9z"/>
      <path fill="#efbe74" d="M13 9h7v9h-7zM16 1h2v3h-2z"/>
      <path fill="#ffe4a7" d="M14 10h3v6h-3z"/>
      <path fill="#7d7485" d="M12 3h9v3h-9zM10 21h13v2H10z"/>
    </g>
    <g id="grass">
      <path fill="#54776b" d="M2 6h2v8H2zM8 2h2v12H8zM14 4h2v10h-2z"/>
      <path fill="#879067" d="M4 8h2v6H4zM10 8h2v6h-2zM16 6h2v8h-2z"/>
    </g>
  </defs>
  <path fill="#0b1422" stroke="#42576c" stroke-width="2"
    d="M9 1H{width + 27}v4h4v4h4v262h-4v4h-4v4H9v-4H5v-4H1V9h4V5h4Z"/>
  <text class="caption" x="18" y="32">GitHub contributions</text>
  <g class="legend" transform="translate({width + 18} 20)">
    <text x="-150" y="11" text-anchor="end">Less</text>
    <use href="#day" x="-139" class="l0"/><use href="#day" x="-123" class="l1"/>
    <use href="#day" x="-107" class="l2"/><use href="#day" x="-91" class="l3"/>
    <use href="#day" x="-75" class="l4"/>
    <text x="0" y="11" text-anchor="end">More</text>
  </g>
  <g transform="translate(18 46)">
  <g class="months">{"".join(labels)}</g>
  {chr(10).join(cells)}
  {trail(width)}
  <g class="walker">
    <g transform="translate(0 134) scale(2)" clip-path="url(#frame)">
      <g class="direction">
        <image class="pose" width="144" height="136" href="data:image/png;base64,{atlas}"/>
      </g>
    </g>
  </g>
  </g>
</svg>
"""


def main():
    days = fetch_days()
    with TemporaryDirectory(dir=ASSETS) as staging:
        for name, animated in [("contributions.svg", True), ("contributions-static.svg", False)]:
            svg = render(days, animated)
            ElementTree.fromstring(svg)
            (Path(staging) / name).write_text(svg, encoding="utf-8", newline="\n")
        for output in Path(staging).iterdir():
            output.replace(ASSETS / output.name)
    print(f"Rendered {len(days)} days from {min(days)} to {max(days)}.")


if __name__ == "__main__":
    main()
