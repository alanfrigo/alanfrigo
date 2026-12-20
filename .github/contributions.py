"""Run python3 .github/contributions.py to refresh the public profile calendar."""

from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import urlopen


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}
        self.heading = ''
        self.in_heading = False

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == 'h2':
            self.in_heading = fields.get('id') == 'js-contribution-activity-description'
        if tag == 'td' and 'data-date' in fields:
            self.days[date.fromisoformat(fields['data-date'])] = int(fields['data-level'])

    def handle_data(self, data):
        if self.in_heading:
            self.heading += data

    def handle_endtag(self, tag):
        if tag == 'h2':
            self.in_heading = False

    def svg(self):
        # Use GitHub's headline, not a sum of the visible day tooltips.
        total = int(self.heading.replace(',', '').split()[0])
        days = sorted(self.days)
        if not 365 <= len(days) <= 372 or (days[-1] - days[0]).days != len(days) - 1:
            raise ValueError('Expected a continuous year of GitHub contributions')
        if not all(0 <= level <= 4 for level in self.days.values()):
            raise ValueError('Unexpected contribution intensity')

        sunday = days[0] - timedelta(days=days[0].isoweekday() % 7)
        last_week = (days[-1] - sunday).days // 7
        shapes = []
        last_label = -4
        for day in days:
            week, row = divmod((day - sunday).days, 7)
            x = 66 + 16 * week
            if day.day == 1 and week >= last_label + 3 and week < last_week:
                shapes.append(f'<text x="{x}" y="83">{day:%b}</text>')
                last_label = week
            shapes.append(f'<rect class="l{self.days[day]}" x="{x}" y="{94 + 16 * row}"/>')
        for i, label in enumerate(('Mon', 'Wed', 'Fri')):
            shapes.append(f'<text x="22" y="{122 + i * 32}">{label}</text>')
        for level in range(5):
            shapes.append(f'<rect class="l{level}" x="{758 + 17 * level}" y="222"/>')

        return f'''<svg xmlns="http://www.w3.org/2000/svg" width="960" height="256" viewBox="0 0 960 256" role="img">
<title>{total:,} GitHub contributions in the last year, through {days[-1]}</title>
<style>
text {{ fill:#b3bde7; font:15px monospace }}
.total {{ fill:#ffedbc; font:bold 24px monospace }}
rect {{ width:13px; height:13px; rx:2px }}
.l0 {{ fill:#2b3150 }} .l1 {{ fill:#206158 }} .l2 {{ fill:#279678 }} .l3 {{ fill:#45cfa4 }} .l4 {{ fill:#8affdf }}
@media (prefers-reduced-motion:no-preference) {{
  .satellite {{ animation:orbit 15s linear infinite }}
  @keyframes orbit {{
    0% {{ transform:translateX(0); opacity:0 }}
    4%, 96% {{ opacity:1 }}
    100% {{ transform:translateX({last_week * 16}px); opacity:0 }}
  }}
}}
</style>
<path fill="#161a35" d="M0 0H960V256H0Z"/>
<text x="22" y="37" class="total">{total:,} contributions in the last year</text>
<text x="935" y="35" text-anchor="end">{days[-1]:%b %d, %Y}</text>
<path stroke="#393865" stroke-dasharray="3 5" d="M66 55H{79 + last_week * 16}"/>
{chr(10).join(shapes)}
<text x="704" y="234">Less</text><text x="851" y="234">More</text>
<g class="satellite">
 <path fill="#8affdf" opacity=".12" d="M72 63L60 206H85L73 63Z"/>
 <path fill="#ffb56b" d="M53 53H92V57H53Z"/>
 <path fill="#80c0d4" d="M51 50H64V60H51ZM81 50H94V60H81Z"/>
 <path stroke="#393865" stroke-width="2" d="M57 50V60M87 50V60M51 55H64M81 55H94"/>
 <path fill="#ffedbc" d="M67 48H78V60H67ZM69 61H76V63H69Z"/>
 <path fill="#ec7990" d="M70 45H75V48H70Z"/>
 <path fill="#206158" d="M70 51H75V56H70Z"/>
 <path fill="#8affdf" d="M71 52H74V54H71Z"/>
</g>
</svg>
'''


if __name__ == '__main__':
    calendar = Calendar()
    with urlopen('https://github.com/users/alanfrigo/contributions', timeout=20) as response:
        calendar.feed(response.read().decode('utf-8'))
    calendar.close()
    target = Path(__file__).resolve().parents[1] / 'assets' / 'contributions.svg'
    target.write_text(calendar.svg(), encoding='utf-8')
