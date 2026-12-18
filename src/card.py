from datetime import date, timedelta
from html import escape
from string import Template

import info

TEMPLATE = Template("""\
<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="$width" height="$height" viewBox="0 0 $width $height" font-family="$font" font-size="${size}px">
  <style>
    text, tspan { white-space: pre; }
    .key { fill: $key; }
    .value { fill: $value; }
    .dim { fill: $dim; }
    .add { fill: $add; }
    .del { fill: $del; }
  </style>
  <rect width="$width" height="$height" rx="15" fill="$bg"/>
  <text fill="$text">
    $left
  </text>
  <text fill="$text">
    $right
  </text>
</svg>
""")


def uptime(born):
    today = date.today()
    years, months, days = today.year - born.year, today.month - born.month, today.day - born.day
    if days < 0:
        months -= 1
        days += (today.replace(day=1) - timedelta(days=1)).day
    if months < 0:
        years, months = years - 1, months + 12
    plural = lambda n, word: f"{n} {word}{'' if n == 1 else 's'}"
    cake = " 🎂" if (today.month, today.day) == (born.month, born.day) else ""
    return f"{plural(years, 'year')}, {plural(months, 'month')}, {plural(days, 'day')}{cake}"


def entry(key, value, width=info.WIDTH):
    parts = key.split(".")
    shown = len(key) + 1
    fill = max(1, width - shown - len(value) - 4)
    keys = '<tspan class="dim">.</tspan>'.join(f'<tspan class="key">{escape(part)}</tspan>' for part in parts)
    return f'<tspan class="dim">. </tspan>{keys}:<tspan class="dim"> {"." * fill} </tspan><tspan class="value">{escape(value)}</tspan>'


def rule(title, width=info.WIDTH):
    return f"{escape(title)} <tspan class=\"dim\">{'—' * (width - len(title) - 1)}</tspan>"


def stats(data):
    number = lambda n: f"{n:,}"
    left = [("Repos", f"{number(data['repos'])} {{Contributed: {number(data['contributed'])}}}"), ("Commits", number(data["commits"]))]
    right = [("Stars", number(data["stars"])), ("Followers", number(data["followers"]))]
    rows = [f"{entry(left[i][0], left[i][1], 40)} <tspan class=\"dim\">|</tspan> {entry(right[i][0], right[i][1], 23)}" for i in range(2)]
    code = f'{number(data["added"] - data["deleted"])} ( <tspan class="add">{number(data["added"])}++</tspan>, <tspan class="del">{number(data["deleted"])}--</tspan> )'
    fill = max(1, info.WIDTH - len("Lines of Code") - 5 - len(f'{number(data["added"] - data["deleted"])} ( {number(data["added"])}++, {number(data["deleted"])}-- )'))
    rows.append(f'<tspan class="dim">. </tspan><tspan class="key">Lines of Code</tspan>:<tspan class="dim"> {"." * fill} </tspan><tspan class="value">{code}</tspan>')
    return rows


def render(theme, rows, data):
    colors = info.THEMES[theme]
    indent = min(len(row) - len(row.lstrip()) for row in rows if row.strip())
    art = [row[indent:] for row in rows]
    column = 15 + (max(len(row) for row in art) + info.GAP) * info.SIZE * 0.6
    lines = [rule(info.HANDLE), entry("Uptime", uptime(info.BORN))]
    lines += [entry(*item) if item else '<tspan class="dim">. </tspan>' for item in info.ABOUT]
    lines += ["", rule("- Contact")] + [entry(*item) for item in info.CONTACT]
    lines += ["", rule("- GitHub Stats")] + stats(data)
    height = 30 + info.LINE * max(len(art), len(lines))
    width = round(column + info.WIDTH * info.SIZE * 0.6 + 15)
    left = "\n    ".join(f'<tspan x="15" y="{30 + info.LINE * i}">{escape(row)}</tspan>' for i, row in enumerate(art))
    right = "\n    ".join(f'<tspan x="{column:.0f}" y="{30 + info.LINE * i}">{line}</tspan>' for i, line in enumerate(lines))
    return TEMPLATE.substitute(colors, width=width, height=height, font=escape(info.FONT), size=info.SIZE, left=left, right=right)
