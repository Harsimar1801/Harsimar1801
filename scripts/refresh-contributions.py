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
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 204"
     width="{width}" height="204" role="img" aria-labelledby="title desc">
  <title id="title">Developer Journey · {LOGIN}</title>
  <desc id="desc">Public GitHub contributions from {first} to {last}, Sunday to Saturday.
  Each square shows GitHub's activity level for one day. The portfolio character stands below the calendar.</desc>
  <style>
    text {{ font: 13px system-ui, sans-serif; fill: #52646d; }}
    .l0 {{ fill: #e1e9f1; }} .l1 {{ fill: #94b7d6; }} .l2 {{ fill: #598bb9; }}
    .l3 {{ fill: #315985; }} .l4 {{ fill: #152734; }}
    .platform {{ fill: #526e88; }}
    .walker {{ transform: translateX({(width - 48) // 4}px); }}
    .direction {{ transform: translateY(-68px); }}
    image {{ image-rendering: pixelated; }}
    @media (prefers-color-scheme: dark) {{
      text {{ fill: #b2c2bf; }}
      .l0 {{ fill: #152734; }} .l1 {{ fill: #295078; }} .l2 {{ fill: #4078ab; }}
      .l3 {{ fill: #7198dc; }} .l4 {{ fill: #a6d5f5; }}
      .platform {{ fill: #34506c; }}
    }}{motion(width) if animated else ""}
  </style>
  <defs>
    <rect id="day" width="12" height="12" rx="1"/>
    <clipPath id="frame"><rect width="24" height="34"/></clipPath>
  </defs>
  {"".join(labels)}
  {chr(10).join(cells)}
  <path class="platform" d="M0 198h{width}v3H0z"/>
  <path class="platform" opacity=".36" d="M0 201h{width}v3H0z"/>
  <g class="walker">
    <g transform="translate(0 134) scale(2)" clip-path="url(#frame)">
      <g class="direction">
        <image class="pose" width="144" height="136" href="data:image/png;base64,{atlas}"/>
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
