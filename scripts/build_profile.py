#!/usr/bin/env python3
"""Build the profile banner (terminal + live GitHub contribution calendar) and the SVG cover cards.

    python scripts/build_profile.py         # refresh assets/portfolio-launch.svg and its README block
    python scripts/build_profile.py cards   # rewrite assets/project-covers/*-card.svg

The banner command needs the GitHub CLI (``gh``) signed in, or GH_TOKEN set as in CI.
"""
import calendar
import hashlib
import html
import json
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOGIN, NAME = "kissie-77", "kk"
RAW = f"https://raw.githubusercontent.com/{LOGIN}/{LOGIN}/main/assets"
START, END = "<!-- CONTRIBUTIONS:START -->", "<!-- CONTRIBUTIONS:END -->"
TZ = timezone(timedelta(hours=8))  # Asia/Shanghai has no DST
LEVELS = ("NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE")
GREENS = ("#e2e8e9", "#c4e5cb", "#8dcc9d", "#4eaa71", "#277e4b")


def window(end):
    """First and last day of the three calendar months ending at `end`, both inclusive."""
    y, m = end.year + (end.month - 4) // 12, (end.month - 4) % 12 + 1
    return date(y, m, min(end.day, calendar.monthrange(y, m)[1])), end


def grid(days, start, end):
    """Weeks as Sunday-first columns of (date, count, level); days outside the window are None."""
    d = start - timedelta(days=(start.weekday() + 1) % 7)
    weeks = []
    while d <= end:
        weeks.append([(x, *days.get(x, (0, 0))) if start <= x <= end else None for x in (d + timedelta(i) for i in range(7))])
        d += timedelta(days=7)
    return weeks


CSS = """
    :root { color-scheme: light; }
    .window { fill: #f8fafb; stroke: #d8e0e7; stroke-width: 2; }
    .bar { fill: #f1f4f6; }
    .divider { stroke: #d8e0e7; stroke-width: 1; }
    .mono { font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "PingFang SC", "Microsoft YaHei", monospace; }
    .title { fill: #526273; font-size: 18px; font-weight: 700; }
    .meta { fill: #9aa7b3; font-size: 12px; letter-spacing: .8px; }
    .body { fill: #566573; font-size: 16px; }
    .prompt { fill: #3478c9; font-size: 16px; font-weight: 700; }
    .ok { fill: #4aa176; font-weight: 700; }
    .line { opacity: 0; animation: reveal 8s ease-in-out infinite; }
    .l1 { animation-delay: .15s } .l2 { animation-delay: .48s } .l3 { animation-delay: .81s }
    .l4 { animation-delay: 1.14s } .l5 { animation-delay: 1.47s } .l6 { animation-delay: 1.80s }
    .l7 { animation-delay: 2.13s } .l8 { animation-delay: 2.46s }
    .ready { fill: #3478c9; font-size: 17px; font-weight: 700; opacity: 0; animation: ready 8s ease-in-out infinite; }
    .cta { fill: #526273; font-size: 14px; letter-spacing: 1.8px; opacity: 0; animation: cta 8s ease-in-out infinite; }
    .contrib-surface { fill: #f8fafb; stroke: #d8e0e7; stroke-width: 1; }
    .contrib-meta { fill: #718092; font-size: 11px; }
    .contrib-heading { fill: #3478c9; font-size: 16px; font-weight: 700; }
    .contrib-total { fill: #3478c9; font-size: 13px; font-weight: 700; }
    .contrib-label { fill: #566573; font-size: 12px; }
    .contrib-month, .contrib-weekday { fill: #627386; font-size: 12px; }
    @keyframes reveal {
      0%, 5% { opacity: 0; transform: translateY(5px); }
      10%, 77% { opacity: 1; transform: translateY(0); }
      88%, 100% { opacity: 0; transform: translateY(-2px); }
    }
    @keyframes ready {
      0%, 42% { opacity: 0; transform: translateY(5px); }
      48%, 82% { opacity: 1; transform: translateY(0); }
      92%, 100% { opacity: 0; }
    }
    @keyframes cta {
      0%, 50% { opacity: 0; }
      57%, 84% { opacity: 1; }
      92%, 100% { opacity: 0; }
    }
    @media (prefers-reduced-motion: reduce) {
      .line, .ready, .cta { animation: none; opacity: 1; transform: none; }
    }
"""


def render_svg(days, start, end):
    """Banner SVG: animated terminal on the left, the contribution calendar on the right."""
    total = sum(c for d, (c, _) in days.items() if start <= d <= end)
    weeks = grid(days, start, end)
    step = 310 / len(weeks)  # the grid always spans the same width; columns flex with the month layout
    cell = step * 0.8
    x0, y0 = 622.21, 209
    panel_h = y0 - 100 + 6 * step + cell + 44
    months = weekdays = cells = ""
    for i, week in enumerate(weeks):
        x = x0 + i * step
        firsts = [d for d, _, _ in (c for c in week if c) if d.day == 1]
        if firsts:
            months += f'<text class="mono contrib-month" x="{x:.2f}" y="196">{firsts[0].month}月</text>\n'
        for row, c in enumerate(week):
            if c:
                d, count, level = c
                cells += (f'<rect class="contrib-day" x="{x:.2f}" y="{y0 + row * step:.2f}" width="{cell:.2f}" '
                          f'height="{cell:.2f}" rx="{cell * 0.16:.2f}" fill="{GREENS[level]}" data-date="{d}">'
                          f'<title>{d} · {count} 次贡献</title></rect>\n')
    for row, t in ((1, "一"), (3, "三"), (5, "五")):
        weekdays += (f'<text class="mono contrib-weekday" x="609.21" y="{y0 + row * step + cell - 5:.2f}" '
                     f'text-anchor="end">{t}</text>\n')
    # panel footer: sync note on the left, the five colour steps on the right
    fy = y0 + 6 * step + cell + 27
    legend = "".join(f'<rect class="contrib-legend" x="{830 + 15 * i}" y="{fy - 10:.2f}" width="11" height="11" rx="2" fill="{c}"/>\n'
                     for i, c in enumerate(GREENS))
    footer = (f'<circle cx="598" cy="{fy - 4:.2f}" r="2.5" fill="#4aa176"/>\n'
              f'<text class="mono contrib-meta" x="608" y="{fy:.2f}">自动同步</text>\n'
              f'<text class="mono contrib-meta" x="809" y="{fy:.2f}">少</text>\n{legend}'
              f'<text class="mono contrib-meta" x="919" y="{fy:.2f}">多</text>\n')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="520" viewBox="0 0 1000 520" role="img" aria-labelledby="title desc" xml:space="preserve">
  <title id="title">{NAME} · GitHub 主页终端与贡献记录</title>
  <desc id="desc">用终端动画介绍 {NAME} 的 AI 应用、多智能体与 RAG 项目。右侧显示 {start} 至 {end}，累计 {total} 次贡献。</desc>
  <style>{CSS}  </style>

  <rect class="window" x="1" y="1" width="998" height="518" rx="18"/>
  <path class="bar" d="M19 2h962a18 18 0 0 1 18 18v31H1V20A18 18 0 0 1 19 2z"/>
  <line class="divider" x1="1" y1="52" x2="999" y2="52"/>
  <circle cx="24" cy="27" r="7" fill="#ef6461"/><circle cx="47" cy="27" r="7" fill="#efbd4e"/><circle cx="70" cy="27" r="7" fill="#55b96f"/>
  <text class="mono meta" x="500" y="31" text-anchor="middle">{NAME}@github — {LOGIN} — 100×30</text>

  <text class="mono title line l1" x="54" y="93">{NAME} OS v1.0.0 — Keep Building</text>
  <text class="mono body line l2" x="54" y="126">[ <tspan class="ok">OK</tspan> ] Load 多智能体内核 multi-agent.core</text>
  <text class="mono body line l3" x="54" y="157">[ <tspan class="ok">OK</tspan> ] Mount /projects   AI 应用 · RAG</text>
  <text class="mono body line l4" x="54" y="188">[ <tspan class="ok">OK</tspan> ] Mount /games      Pygame 小游戏</text>
  <text class="mono body line l5" x="54" y="219">[ <tspan class="ok">OK</tspan> ] Mount /repomesh   多仓协同</text>
  <text class="mono prompt line l6" x="54" y="267">{NAME}@github ~ % <tspan class="body">whoami</tspan></text>
  <text class="mono body line l7" x="54" y="298">{NAME} · AI 应用 / 多智能体 / RAG</text>
  <text class="mono prompt line l8" x="54" y="346">{NAME}@github ~ % <tspan class="body">cat daily-ai-news</tspan></text>
  <text class="mono ready" x="54" y="389">SYSTEM READY ▌</text>
  <text class="mono cta" x="500" y="448" text-anchor="middle">每天 10:00 更新 · 每日 AI 事件</text>

  <g id="contributions-panel" role="img" aria-labelledby="contrib-title contrib-desc">
    <title id="contrib-title">GitHub 贡献记录</title>
    <desc id="contrib-desc">{start} 至 {end}，累计 {total} 次贡献。每列一周，周日为第一行。</desc>
    <rect class="contrib-surface" x="574" y="100" width="374" height="{panel_h:.2f}" rx="12"/>
    <path class="bar" d="M586 100h350a12 12 0 0 1 12 12v16H574v-16a12 12 0 0 1 12-12z"/>
    <line class="divider" x1="575" y1="129" x2="947" y2="129"/>
    <circle cx="589" cy="115" r="3" fill="#ef6461"/><circle cx="599" cy="115" r="3" fill="#efbd4e"/><circle cx="609" cy="115" r="3" fill="#55b96f"/>
    <text class="mono contrib-meta" x="761" y="119" text-anchor="middle">contributions</text>
    <text class="mono contrib-heading" x="594" y="155">GitHub 贡献记录</text>
    <text class="mono contrib-total" x="928" y="155" text-anchor="end">累计 {total}</text>
    <text class="mono contrib-label" x="594" y="175">{start} — {end}</text>
{months}{weekdays}{cells}{footer}  </g>
</svg>
"""


def update_readme(readme, svg, start, end, total):
    """Swap the CONTRIBUTIONS block for the new banner; a content hash busts GitHub's image cache."""
    v = hashlib.sha1(svg.encode()).hexdigest()[:12]
    block = (f'{START}\n<p align="center">\n  <img width="1000" src="{RAW}/portfolio-launch.svg?v={v}" '
             f'alt="{NAME} 的终端与 GitHub 贡献记录：{start} 至 {end}，共 {total} 次贡献">\n</p>\n{END}')
    a, b = readme.index(START), readme.index(END) + len(END)
    return readme[:a] + block + readme[b:]


ROBOT = """
<g transform="translate(1790 520) scale(.82)">
  <g stroke-width="14" stroke-linecap="round" fill="none">
    <path d="M-330 -140 q 20 -30 50 -30" stroke="#f27932"/>
    <path d="M300 -250 q 30 10 40 40" stroke="#3478c9"/>
    <path d="M-340 110 q -10 30 10 50" stroke="#3478c9"/>
  </g>
  <line x1="-80" y1="-300" x2="-112" y2="-372" stroke="#b9bec6" stroke-width="12" stroke-linecap="round"/>
  <circle cx="-114" cy="-380" r="22" fill="#f27932"/>
  <line x1="80" y1="-300" x2="112" y2="-372" stroke="#b9bec6" stroke-width="12" stroke-linecap="round"/>
  <circle cx="114" cy="-380" r="22" fill="#f27932"/>
  <rect x="-160" y="-30" width="320" height="300" rx="90" fill="#dcdfe4" stroke="#b9bec6" stroke-width="8"/>
  <rect x="-235" y="0" width="70" height="180" rx="35" fill="#cfd3d9"/>
  <rect x="165" y="0" width="70" height="180" rx="35" fill="#cfd3d9"/>
  <rect x="-110" y="255" width="90" height="115" rx="40" fill="#cfd3d9"/>
  <rect x="20" y="255" width="90" height="115" rx="40" fill="#cfd3d9"/>
  <rect x="-190" y="-300" width="380" height="270" rx="120" fill="#dcdfe4" stroke="#b9bec6" stroke-width="8"/>
  <rect x="-225" y="-215" width="36" height="90" rx="18" fill="#cfd3d9"/>
  <rect x="189" y="-215" width="36" height="90" rx="18" fill="#cfd3d9"/>
  <rect x="-140" y="-250" width="280" height="180" rx="80" fill="#f4f5f7"/>
  <circle cx="-55" cy="-165" r="22" fill="#2b2f36"/><circle cx="55" cy="-165" r="22" fill="#2b2f36"/>
  <path d="M-30 -118 Q0 -92 30 -118" stroke="#2b2f36" stroke-width="10" fill="none" stroke-linecap="round"/>
  <rect x="-70" y="70" width="140" height="120" rx="30" fill="#f4f5f7"/>
</g>
"""

PROPS = {
    "mesh": """<g transform="translate(2010 520) scale(.9)" stroke="#3478c9" stroke-width="14" fill="#f8fafb">
  <path d="M20 60 L100 0 L170 80 L90 140 Z M20 60 L170 80 M100 0 L90 140" fill="none"/>
  <circle cx="20" cy="60" r="26"/><circle cx="100" cy="0" r="26"/><circle cx="170" cy="80" r="26"/><circle cx="90" cy="140" r="26"/>
</g>""",
    "glasses": """<g transform="translate(2005 560) scale(.95)">
  <rect x="0" y="30" width="180" height="70" rx="30" fill="#1f2937"/>
  <rect x="18" y="48" width="144" height="34" rx="17" fill="#7dd3fc"/>
</g>""",
    "burger": """<g transform="translate(2005 540) scale(.95)">
  <path d="M10 60 Q90 -30 170 60 Z" fill="#f59e0b"/>
  <rect x="0" y="62" width="180" height="16" rx="8" fill="#65a30d"/>
  <rect x="8" y="80" width="164" height="30" rx="12" fill="#92400e"/>
  <rect x="10" y="114" width="160" height="28" rx="14" fill="#f59e0b"/>
  <circle cx="60" cy="34" r="5" fill="#fff7ed"/><circle cx="100" cy="22" r="5" fill="#fff7ed"/><circle cx="130" cy="40" r="5" fill="#fff7ed"/>
</g>""",
    "mushroom": """<g transform="translate(2005 560) scale(.95)">
  <path d="M0 80 Q0 -10 90 -10 Q180 -10 180 80 Z" fill="#e11d48"/>
  <circle cx="45" cy="30" r="14" fill="#fff7ed"/><circle cx="125" cy="22" r="14" fill="#fff7ed"/><circle cx="90" cy="62" r="12" fill="#fff7ed"/>
  <rect x="50" y="80" width="80" height="70" rx="25" fill="#fff7ed" stroke="#e7d6c8" stroke-width="6"/>
  <circle cx="75" cy="112" r="6" fill="#2b2f36"/><circle cx="105" cy="112" r="6" fill="#2b2f36"/>
</g>""",
    "braces": """<g font-family="ui-monospace,Menlo,Consolas,monospace" font-size="170" font-weight="700" fill="#3478c9" text-anchor="middle">
  <text x="2085" y="640">{</text><text x="2085" y="800">}</text>
</g>""",
}

CARDS = [  # file stem, title, subtitle, window label, prop
    ("repomesh", "RepoMesh", "多仓协同交付控制台", "共创", "mesh"),
    ("rokid-lottie-test", "Rokid Lottie", "极简 AIUI · lottie 渲染验证", "实验", "glasses"),
    ("hamburger-game", "汉堡小游戏", "Pygame 汉堡制作经营小游戏", "游戏", "burger"),
    ("super-mario-python", "超级马里奥", "Pygame 版 Super Mario", "游戏", "mushroom"),
    ("api-helper", "API Helper", "API 辅助工具", "实验", "braces"),
]


def card_svg(title, subtitle, label, prop):
    """Light window card in the same frame as the artwork covers, with a flat mascot and a prop."""
    title, subtitle, label = map(html.escape, (title, subtitle, label))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="2252" height="906" viewBox="0 0 2252 906" role="img" aria-labelledby="card-title">
  <title id="card-title">{title}：{subtitle}</title>
  <style>
    .ui {{ font-family: "PingFang SC", "Microsoft YaHei", "Noto Sans SC", system-ui, sans-serif; }}
    .title {{ font-size: 170px; font-weight: 800; fill: #232527; }}
    .sub {{ font-size: 80px; font-weight: 700; fill: #3b3f46; }}
    .label {{ font-size: 72px; font-weight: 700; fill: #526d96; }}
  </style>
  <rect width="2252" height="906" fill="#ffffff"/>
  <rect x="4" y="4" width="2244" height="898" rx="26" fill="#fffdf8" stroke="#6b80a3" stroke-width="4"/>
  <path d="M30 4h2192a26 26 0 0 1 26 26v99H4V30A26 26 0 0 1 30 4z" fill="#e7edf8"/>
  <rect x="4" y="128" width="2244" height="2" fill="#e1e3e6"/>
  <circle cx="48" cy="64" r="10" fill="#8a9bb8"/><circle cx="80" cy="64" r="10" fill="#8a9bb8"/><circle cx="112" cy="64" r="10" fill="#8a9bb8"/>
  <rect x="144" y="36" width="58" height="58" rx="10" fill="none" stroke="#526d96" stroke-width="4"/>
  <rect x="157" y="50" width="9" height="9" fill="#526d96"/><rect x="179" y="50" width="9" height="9" fill="#526d96"/>
  <rect x="157" y="74" width="9" height="9" fill="#526d96"/><rect x="179" y="74" width="9" height="9" fill="#526d96"/>
  <text x="230" y="92" class="ui label">{label}</text>
  <rect x="2080" y="80" width="28" height="3" fill="#97a8c1"/>
  <rect x="2133" y="48" width="35" height="35" rx="4" fill="none" stroke="#97a8c1" stroke-width="4"/>
  <path d="M2196 51 L2224 80 M2224 51 L2196 80" stroke="#97a8c1" stroke-width="4" stroke-linecap="round"/>
  <rect x="66.5" y="174.5" width="2119" height="667" rx="24" fill="#fffdf8" stroke="#24262d" stroke-width="3"/>
  <text x="230" y="470" class="ui title">{title}</text>
  <path d="M240 548 C 480 518, 900 518, 1120 544" stroke="#f27932" stroke-width="22" fill="none" stroke-linecap="round"/>
  <text x="230" y="696" class="ui sub">{subtitle}</text>
{ROBOT}  {PROPS[prop]}
</svg>
"""


def write_cards():
    for stem, title, subtitle, label, prop in CARDS:
        out = ROOT / "assets/project-covers" / f"{stem}-card.svg"
        out.write_text(card_svg(title, subtitle, label, prop), encoding="utf-8", newline="")
        print("wrote", out.relative_to(ROOT))


def fetch_calendar(login):
    """date -> (count, level) for the past year, read from GitHub's public contribution calendar."""
    query = ("query($login: String!) { user(login: $login) { contributionsCollection { contributionCalendar "
             "{ weeks { contributionDays { date contributionCount contributionLevel } } } } } }")
    out = subprocess.run(["gh", "api", "graphql", "-f", f"query={query}", "-F", f"login={login}"],
                         check=True, capture_output=True, text=True, encoding="utf-8").stdout
    weeks = json.loads(out)["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return {date.fromisoformat(d["date"]): (d["contributionCount"], LEVELS.index(d["contributionLevel"]))
            for w in weeks for d in w["contributionDays"]}


def refresh_banner():
    start, end = window(datetime.now(TZ).date())
    days = fetch_calendar(LOGIN)
    svg = render_svg(days, start, end)
    total = sum(c for d, (c, _) in days.items() if start <= d <= end)
    (ROOT / "assets/portfolio-launch.svg").write_text(svg, encoding="utf-8", newline="")
    readme = ROOT / "README.md"
    readme.write_text(update_readme(readme.read_text(encoding="utf-8"), svg, start, end, total),
                      encoding="utf-8", newline="")
    print(f"banner {start} — {end}, {total} contributions")


if __name__ == "__main__":
    if sys.argv[1:] == ["cards"]:
        write_cards()
    else:
        refresh_banner()
