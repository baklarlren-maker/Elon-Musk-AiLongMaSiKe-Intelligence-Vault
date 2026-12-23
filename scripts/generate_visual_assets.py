# -*- coding: utf-8 -*-
"""
生成马斯克全维情报库双模式视觉资产（Light / Dark 均高对比、离线与飞书 100% 可读）：
- raw/assets/divider-top.svg
- raw/assets/divider-bottom.svg
- raw/assets/musk-vault-header-light.png
- raw/assets/musk-vault-header-dark.png
"""
from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "raw" / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)


def write_dividers() -> None:
    top_svg = """<svg xmlns="http://www.w3.org/2000/svg" width="900" height="20" viewBox="0 0 900 20" fill="none" role="img" aria-label="divider top">
  <defs>
    <linearGradient id="gMuskTop" x1="0" y1="0" x2="900" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#64748b" stop-opacity="0"/>
      <stop offset="25%" stop-color="#38bdf8" stop-opacity="0.75"/>
      <stop offset="50%" stop-color="#0284c7" stop-opacity="1"/>
      <stop offset="75%" stop-color="#10b981" stop-opacity="0.75"/>
      <stop offset="100%" stop-color="#64748b" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <line x1="20" y1="10" x2="880" y2="10" stroke="url(#gMuskTop)" stroke-width="1.8"/>
  <circle cx="450" cy="10" r="4" fill="#0ea5e9"/>
  <circle cx="432" cy="10" r="2" fill="#10b981"/>
  <circle cx="468" cy="10" r="2" fill="#10b981"/>
</svg>
"""
    bottom_svg = """<svg xmlns="http://www.w3.org/2000/svg" width="900" height="20" viewBox="0 0 900 20" fill="none" role="img" aria-label="divider bottom">
  <defs>
    <linearGradient id="gMuskBot" x1="0" y1="0" x2="900" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#64748b" stop-opacity="0"/>
      <stop offset="50%" stop-color="#64748b" stop-opacity="0.9"/>
      <stop offset="100%" stop-color="#64748b" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <line x1="60" y1="10" x2="840" y2="10" stroke="url(#gMuskBot)" stroke-width="1.5"/>
  <rect x="446" y="6" width="8" height="8" rx="2" fill="#0ea5e9"/>
</svg>
"""
    (ASSETS / "divider-top.svg").write_text(top_svg, encoding="utf-8")
    (ASSETS / "divider-bottom.svg").write_text(bottom_svg, encoding="utf-8")


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = (
        [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\segoeuib.ttf"]
        if bold
        else [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\segoeui.ttf"]
    )
    for fp in candidates:
        if Path(fp).exists():
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def render_banner(out_path: Path, dark: bool) -> None:
    W, H = 1600, 520
    if dark:
        bg = (13, 17, 23)
        grid = (26, 35, 50)
        card_bg = (22, 27, 34)
        card_border = (48, 54, 61)
        fg_main = (240, 246, 252)
        fg_sub = (139, 148, 158)
        accent_blue = (56, 189, 248)
        accent_green = (52, 211, 153)
        accent_amber = (251, 191, 36)
        pill_bg = (24, 48, 72)
    else:
        bg = (248, 250, 252)
        grid = (226, 232, 240)
        card_bg = (255, 255, 255)
        card_border = (203, 213, 225)
        fg_main = (15, 23, 42)
        fg_sub = (71, 85, 105)
        accent_blue = (2, 132, 199)
        accent_green = (5, 150, 105)
        accent_amber = (217, 119, 6)
        pill_bg = (224, 242, 254)

    img = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(img)

    # Subtle engineering grid
    for x in range(0, W, 40):
        draw.line([(x, 0), (x, H)], fill=grid, width=1)
    for y in range(0, H, 40):
        draw.line([(0, y), (W, y)], fill=grid, width=1)

    # Outer frame border
    draw.rounded_rectangle([24, 24, W - 24, H - 24], radius=22, outline=card_border, width=2)

    # Top accent bar
    draw.rounded_rectangle([60, 54, 480, 90], radius=18, fill=pill_bg)
    f_pill = load_font(18, bold=True)
    draw.text((80, 61), "OPEN-SOURCE INTELLIGENCE · SSOT V2", font=f_pill, fill=accent_blue)

    # Main title & subtitle
    f_title = load_font(48, bold=True)
    f_sub = load_font(23, bold=False)
    draw.text((60, 106), "埃隆·马斯克 (Elon Musk) 全生命周期情报中枢", font=f_title, fill=fg_main)
    draw.text(
        (60, 174),
        "RAW 只读证据隔离 · WIKI 星级必读与活体百科 · 阮一峰式期刊编纂 · GitHub / Obsidian / 飞书三端同源",
        font=f_sub,
        fill=fg_sub,
    )

    # 3 architectural flow cards
    cards = [
        (
            "01 · RAW 原始只读证据层",
            accent_amber,
            ["SEC EDGAR 原始 XML / 8-K", "SpaceX LL2 原始 JSON 快照", "播客原声逐字稿 & 历史底稿", "严禁直推群聊，仅作证据锚"],
        ),
        (
            "02 · WIKI & 期刊认知提炼层",
            accent_blue,
            ["Reading Roadmap 五阶路线图", "六大公司动态活体百科 (6 Entities)", "19 条言行承诺账本 + Top 30 经典", "日常精读 + 每周观察周刊双轨"],
        ),
        (
            "03 · 四端同步与门禁发布层",
            accent_green,
            ["GitHub SSOT + Actions 每日巡检", "Obsidian 双链图谱离线零延迟", "飞书降级文档 + 星级多维表格", "lint_vault.py 0 ERROR 自动门禁"],
        ),
    ]

    card_w = 468
    gap = 38
    start_x = 60
    top_y = 242
    bot_y = 468
    f_ctitle = load_font(22, bold=True)
    f_item = load_font(18, bold=False)

    for idx, (ctitle, accent, items) in enumerate(cards):
        x0 = start_x + idx * (card_w + gap)
        x1 = x0 + card_w
        draw.rounded_rectangle([x0, top_y, x1, bot_y], radius=16, fill=card_bg, outline=card_border, width=2)
        draw.rounded_rectangle([x0, top_y, x1, top_y + 8], radius=4, fill=accent)
        draw.text((x0 + 22, top_y + 24), ctitle, font=f_ctitle, fill=accent)
        for j, line in enumerate(items):
            draw.text((x0 + 24, top_y + 68 + j * 36), f"•  {line}", font=f_item, fill=fg_main)
        if idx < 2:
            ax = x1 + 9
            ay = (top_y + bot_y) // 2
            draw.polygon([(ax, ay - 10), (ax + 18, ay), (ax, ay + 10)], fill=accent_blue)

    img.save(out_path, "PNG", optimize=True)
    print(f"[OK] Rendered {out_path.name} ({W}x{H})")


def main() -> None:
    write_dividers()
    render_banner(ASSETS / "musk-vault-header-light.png", dark=False)
    render_banner(ASSETS / "musk-vault-header-dark.png", dark=True)


if __name__ == "__main__":
    main()
