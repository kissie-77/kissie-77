#!/usr/bin/env python3
"""生成个人主页的横幅和项目封面图（SVG，样式参照窗口卡片，不复制他人素材）。"""
import html, os, textwrap

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "project-covers")
os.makedirs(OUT, exist_ok=True)
os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)

def esc(s):
    return html.escape(s)

def window_chrome(width):
    return f'''<circle cx="28" cy="26" r="7" fill="#ff5f57"/><circle cx="52" cy="26" r="7" fill="#febc2e"/><circle cx="76" cy="26" r="7" fill="#28c840"/>'''

def cover(name, title, desc, lang, color1, color2, accent, fname):
    # 手动断行：中文按字符，英文按词，简单按 24 个字符宽估算
    lines = []
    for para in desc.split("\n"):
        lines.extend(textwrap.wrap(para, width=26, break_long_words=False, break_on_hyphens=False) or [""])
    desc_svg = "".join(
        f'<text x="48" y="{210 + i*34}" font-family="PingFang SC, Microsoft YaHei, sans-serif" font-size="22" fill="#e6edf3" opacity="0.92">{esc(l)}</text>'
        for i, l in enumerate(lines[:4])
    )
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="800" height="500" viewBox="0 0 800 500">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{color1}"/><stop offset="100%" stop-color="{color2}"/>
    </linearGradient>
    <linearGradient id="glass" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.16"/><stop offset="100%" stop-color="#ffffff" stop-opacity="0.04"/>
    </linearGradient>
  </defs>
  <rect width="800" height="500" rx="24" fill="url(#bg)"/>
  <rect x="24" y="24" width="752" height="452" rx="18" fill="#0d1117" fill-opacity="0.55"/>
  <rect x="24" y="24" width="752" height="452" rx="18" fill="url(#glass)"/>
  {window_chrome(800)}
  <text x="100" y="33" font-family="monospace" font-size="16" fill="#8b949e">~/projects/{esc(name)}</text>
  <text x="48" y="130" font-family="PingFang SC, Microsoft YaHei, sans-serif" font-size="44" font-weight="700" fill="#ffffff">{esc(title)}</text>
  <rect x="48" y="152" width="72" height="6" rx="3" fill="{accent}"/>
  {desc_svg}
  <g font-family="monospace" font-size="18" fill="#c9d1d9">
    <text x="48" y="430">● {esc(lang)}</text>
    <text x="48" y="462" fill="{accent}">github.com/kissie-77/{esc(name)} →</text>
  </g>
</svg>
'''
    with open(os.path.join(OUT, fname), "w", encoding="utf-8") as f:
        f.write(svg)

PROJECTS = [
    ("MultiAgent-Werewolf", "AI 狼人杀", "多智能体 + 大模型异步集成\nAI-powered Werewolf game", "Python", "#7c3aed", "#1e1b4b", "#a78bfa", "multiagent-werewolf-window.svg"),
    ("Enterprise-Knowledge-Base-Q-A-Agent", "企业知识库问答", "基于 RAG 的智能问答系统\n文档上传 · 向量检索 · 大模型问答", "Python", "#0ea5e9", "#0c4a6e", "#38bdf8", "enterprise-knowledge-base-window.svg"),
    ("earth-online", "Earth Online 🌍", "地图旅行系统\n地点 × 记忆 × 音乐 × 成就", "TypeScript", "#059669", "#022c22", "#34d399", "earth-online-window.svg"),
    ("rokid-lottie-test", "Rokid Lottie", "极简 AIUI 项目\n验证 lottie-view 渲染", "Ink", "#f59e0b", "#451a03", "#fbbf24", "rokid-lottie-test-window.svg"),
    ("daily-ai-news", "每日 AI 事件 📰", "每天 10:00 更新\n精选当日最热 AI 新闻", "Python", "#e11d48", "#4c0519", "#fb7185", "daily-ai-news-window.svg"),
    ("hamburger_game", "汉堡小游戏 🍔", "Pygame 汉堡制作经营小游戏\n按订单拖食材 · 解锁关卡", "Python", "#ea580c", "#431407", "#fb923c", "hamburger-game-window.svg"),
    ("super-mario-python", "超级马里奥", "Pygame 版 Super Mario\n关卡 · 精灵 · 音效 · 语音控制", "Python", "#dc2626", "#450a0a", "#f87171", "super-mario-python-window.svg"),
    ("api-helper", "API Helper", "API 辅助工具", "—", "#475569", "#0f172a", "#94a3b8", "api-helper-window.svg"),
]

for p in PROJECTS:
    cover(*p)

banner = '''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="320" viewBox="0 0 1000 320">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#1e1b4b"/><stop offset="55%" stop-color="#0d1117"/><stop offset="100%" stop-color="#022c22"/>
    </linearGradient>
  </defs>
  <rect width="1000" height="320" rx="24" fill="url(#bg)"/>
  <rect x="20" y="20" width="960" height="280" rx="16" fill="#0d1117" fill-opacity="0.72" stroke="#30363d"/>
  <circle cx="52" cy="48" r="7" fill="#ff5f57"/><circle cx="76" cy="48" r="7" fill="#febc2e"/><circle cx="100" cy="48" r="7" fill="#28c840"/>
  <text x="124" y="55" font-family="monospace" font-size="16" fill="#8b949e">kk@github: ~</text>
  <g font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="21">
    <text x="48" y="108" fill="#7ee787">$ whoami</text>
    <text x="48" y="142" fill="#e6edf3">kk — AI 应用 · 多智能体 · RAG · 小游戏</text>
    <text x="48" y="182" fill="#7ee787">$ ls projects</text>
    <text x="48" y="216" fill="#58a6ff">MultiAgent-Werewolf  ·  企业知识库问答  ·  Earth Online  ·  每日 AI 事件</text>
    <text x="48" y="256" fill="#7ee787">$ cat daily-ai-news</text>
    <text x="48" y="290" fill="#e6edf3">每天 10:00 更新 · 8 个公开仓库 · github.com/kissie-77</text>
  </g>
</svg>
'''
with open(os.path.join(ROOT, "assets", "banner.svg"), "w", encoding="utf-8") as f:
    f.write(banner)

print("done:", sorted(os.listdir(OUT)))
print("banner:", os.path.exists(os.path.join(ROOT, "assets", "banner.svg")))
