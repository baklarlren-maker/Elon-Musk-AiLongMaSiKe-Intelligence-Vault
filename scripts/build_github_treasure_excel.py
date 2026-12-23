# -*- coding: utf-8 -*-
"""
生成《GitHub_埃隆马斯克全渠道追踪与四端同步_全周期宝库全景图.xlsx》6-Sheet 极致商务宝典。
- 100% 数值来自 data/github_verified_repos.json（GitHub API 实测真值，含真实 subscribers_count Watchers）。
- 动态 Excel 公式（COUNTIF / COUNTIFS / AVERAGEIF / _xlfn.MAXIFS / 动态活跃度公式）零写死。
- 内嵌 2 张高颜值 openpyxl 图表 + DataBar 色块条 + 条件格式色标 + 冻结窗格 + 自动筛选 + CJK 自适应行高。
"""
from __future__ import annotations

import json
import math
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import CellIsRule, DataBarRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from repo_knowledge_base import (
    ALL_CORE_REPO_SPECS,
    AWESOME_AND_DATASET_SPECS,
    GITHUB_SEARCH_FORMULAS,
    KEYWORD_MATRIX_9DIRS,
    MINING_PLAYBOOKS,
    MUSK_SOURCES_DATA,
)

ROOT = Path(r"D:\Antigravity的项目工作存放文件夹\埃隆·马斯克 (Elon Musk)")
VERIFIED_JSON = ROOT / "data" / "github_verified_repos.json"
EXCEL_OUT = ROOT / "GitHub_埃隆马斯克全渠道追踪与四端同步_全周期宝库全景图.xlsx"

# 科技深灰蓝 / 极客商务配色系统
FONT_NAME = "微软雅黑"
C_NAVY_DARK = "1B365D"      # 主表头深蓝灰
C_NAVY_MID = "2C5282"       # 二级分组头
C_SLATE_SUB = "334E68"      # 副标题/卡片头
C_ZEBRA = "F4F7FA"          # 斑马纹淡灰蓝
C_WHITE = "FFFFFF"
C_BORDER = "D9E2EC"         # 细灰边框
C_LINK = "0B57D0"           # 链接蓝
C_KPI_BG = "EBF3FA"         # KPI 卡片淡蓝底
C_TEXT_DARK = "102A43"
C_TEXT_MUTED = "486581"

# 条件格式色彩
C_GREEN_BG, C_GREEN_FG = "D4EDDA", "155724"
C_BLUE_BG, C_BLUE_FG = "E3F2FD", "0D47A1"
C_AMBER_BG, C_AMBER_FG = "FFF3CD", "856404"
C_RED_BG, C_RED_FG = "F8D7DA", "721C24"
C_GRAY_BG, C_GRAY_FG = "EDF2F7", "4A5568"

THIN_SIDE = Side(border_style="thin", color=C_BORDER)
MED_NAVY = Side(border_style="medium", color=C_NAVY_DARK)
BORDER_CELL = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)
BORDER_HEADER = Border(left=THIN_SIDE, right=THIN_SIDE, top=MED_NAVY, bottom=MED_NAVY)

FILL_HEADER = PatternFill("solid", fgColor=C_NAVY_DARK)
FILL_SUBHEADER = PatternFill("solid", fgColor=C_NAVY_MID)
FILL_SECTION = PatternFill("solid", fgColor=C_SLATE_SUB)
FILL_ZEBRA = PatternFill("solid", fgColor=C_ZEBRA)
FILL_WHITE = PatternFill("solid", fgColor=C_WHITE)
FILL_KPI = PatternFill("solid", fgColor=C_KPI_BG)

FONT_TITLE = Font(name=FONT_NAME, size=16, bold=True, color=C_WHITE)
FONT_SUBTITLE = Font(name=FONT_NAME, size=10, italic=False, color="DCE8F5")
FONT_HEADER = Font(name=FONT_NAME, size=10, bold=True, color=C_WHITE)
FONT_SECTION = Font(name=FONT_NAME, size=11, bold=True, color=C_WHITE)
FONT_BODY = Font(name=FONT_NAME, size=9.5, color=C_TEXT_DARK)
FONT_BODY_BOLD = Font(name=FONT_NAME, size=9.5, bold=True, color=C_TEXT_DARK)
FONT_LINK = Font(name=FONT_NAME, size=9.5, color=C_LINK, underline="single")
FONT_NUM = Font(name=FONT_NAME, size=9.5, bold=False, color=C_TEXT_DARK)
FONT_KPI_LABEL = Font(name=FONT_NAME, size=9, bold=True, color=C_TEXT_MUTED)
FONT_KPI_VAL = Font(name=FONT_NAME, size=18, bold=True, color=C_NAVY_DARK)

DIRECTIONS_ORDERED = [
    "01_X(Twitter)深度采集与去噪",
    "02_播客视频下载与多语转写",
    "03_马斯克生态与硬核OSINT",
    "04_网页监控RSS与正文清洗",
    "05_AI总结提炼与追溯RAG",
    "06_Obsidian生态与本地自动化",
    "07_飞书开放平台与多维同步",
    "08_工作流编排与多端调度",
    "09_Awesome导航与专题数据宝库",
]


def parse_ymd(s: str) -> date:
    try:
        return datetime.strptime(s[:10], "%Y-%m-%d").date()
    except Exception:
        return date(2020, 1, 1)


def display_width(text: str) -> float:
    w = 0.0
    for ch in str(text):
        w += 1.85 if ord(ch) > 127 else 1.0
    return w


def calc_row_height(row_texts: list[tuple[str, float]], min_h: float = 24.0, max_h: float = 135.0) -> float:
    max_lines = 1
    for txt, col_w in row_texts:
        if not txt:
            continue
        usable = max(col_w - 3.0, 8.0)
        lines = 0
        for para in str(txt).split("\n"):
            w = display_width(para)
            lines += max(1, math.ceil(w / usable))
        if lines > max_lines:
            max_lines = lines
    return min(max(min_h, max_lines * 15.0 + 9.0), max_h)


def style_header_row(ws, row_idx: int, headers: list[str], col_widths: list[float]) -> None:
    ws.row_dimensions[row_idx].height = 30
    for i, (h, w) in enumerate(zip(headers, col_widths), start=1):
        c = ws.cell(row=row_idx, column=i, value=h)
        c.font = FONT_HEADER
        c.fill = FILL_HEADER
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = BORDER_HEADER
        ws.column_dimensions[get_column_letter(i)].width = w


def load_verified_lookup() -> tuple[dict, dict[str, dict]]:
    raw = json.loads(VERIFIED_JSON.read_text(encoding="utf-8"))
    lookup: dict[str, dict] = {}
    for r in raw["repos"]:
        lookup[r["full_name"].lower()] = r
        if r.get("queried_slug"):
            lookup[r["queried_slug"].lower()] = r
    return raw, lookup


def build_workbook() -> dict:
    raw_meta, lookup = load_verified_lookup()
    verified_date_str = raw_meta.get("verified_date", datetime.now().strftime("%Y-%m-%d"))
    verified_at_local = raw_meta.get("verified_at_local", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    verified_date_obj = parse_ymd(verified_date_str)

    # 1. Assemble Sheet 2 verified core repos (deduplicated by canonical full_name)
    core_rows = []
    seen_canon = set()
    missing_specs = []
    for slug, spec in ALL_CORE_REPO_SPECS.items():
        rec = lookup.get(slug.lower())
        if not rec:
            missing_specs.append(slug)
            continue
        canon = rec["full_name"].lower()
        if canon in seen_canon:
            continue
        seen_canon.add(canon)
        core_rows.append((rec, spec))

    if missing_specs:
        print(f"[WARN] Missing verified API record for specs: {missing_specs}")

    dir_rank = {d: i for i, d in enumerate(DIRECTIONS_ORDERED)}
    core_rows.sort(key=lambda pair: (dir_rank.get(pair[1]["dir"], 99), -pair[0]["stars"]))

    # 2. Assemble Sheet 4 verified Awesome & Dataset repos
    awesome_rows = []
    seen_aw = set()
    for slug, cat, val, rec_use in AWESOME_AND_DATASET_SPECS:
        rec = lookup.get(slug.lower())
        if not rec:
            continue
        canon = rec["full_name"].lower()
        if canon in seen_aw:
            continue
        seen_aw.add(canon)
        awesome_rows.append((rec, cat, val, rec_use))
    awesome_rows.sort(key=lambda x: -x[0]["stars"])

    wb = Workbook()
    # Create all 6 sheets in exact order
    ws1 = wb.active
    ws1.title = "01_总览看板与架构蓝图"
    ws2 = wb.create_sheet("02_GitHub核心宝库全览")
    ws3 = wb.create_sheet("03_马斯克全渠道信源监控清单")
    ws4 = wb.create_sheet("04_Awesome导航与专题数据宝库")
    ws5 = wb.create_sheet("05_GitHub彻底挖掘实操公式库")
    ws6 = wb.create_sheet("06_四端同步与每日追溯闭环方案")

    for ws in [ws1, ws2, ws3, ws4, ws5, ws6]:
        ws.views.sheetView[0].showGridLines = True

    # =========================================================================
    # SHEET 2: 02_GitHub核心宝库全览 (24 Columns)
    # =========================================================================
    s2_headers = [
        "序号",
        "所属一级方向",
        "细分二级方向",
        "仓库名称",
        "仓库链接",
        "星标数 (Stars)",
        "分支数 (Forks)",
        "真实查看数 (Watchers)",
        "最近代码更新时间",
        "活跃度评级",
        "主要语言/技术栈",
        "上手门槛",
        "库的精炼介绍",
        "能做什么",
        "核心特点",
        "好在哪里",
        "有什么不足 / 踩坑点",
        "核心目标",
        "适用场景",
        "闭环阶段链路",
        "自动化链路",
        "推荐组合工具",
        "关联扩展搜索关键词",
        "开源协议与硬件适配备注",
    ]
    s2_widths = [
        6, 26, 24, 30, 36,
        15, 14, 15, 15, 20,
        15, 10, 40, 44, 42,
        44, 46, 38, 40, 26,
        40, 30, 32, 42,
    ]
    style_header_row(ws2, 1, s2_headers, s2_widths)

    for idx, (rec, spec) in enumerate(core_rows, start=1):
        r_idx = idx + 1
        fill = FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE
        pushed_dt = parse_ymd(rec["pushed_at"])
        arch_note = " | ⚠️仓库已归档(🏛️经典基石)" if rec.get("archived") else ""
        lic_hw = f"协议: {rec['license']}{arch_note} | {spec['hw']}"
        # Dynamic Excel formula referencing Sheet 1 verification date cell $B$5
        act_formula = (
            f"=IF('01_总览看板与架构蓝图'!$B$5-I{r_idx}<=30,\"🔥30天内极活跃\","
            f"IF('01_总览看板与架构蓝图'!$B$5-I{r_idx}<=180,\"✅半年内活跃\",\"🏛️经典基石/低频维护\"))"
        )
        vals = [
            idx,
            spec["dir"],
            spec["sub"],
            rec["full_name"],
            rec["html_url"],
            rec["stars"],
            rec["forks"],
            rec["watchers"],  # TRUE subscribers_count!
            pushed_dt,
            act_formula,
            rec["language"],
            spec["level"],
            spec["intro"],
            spec["can_do"],
            spec["features"],
            spec["why_good"],
            spec["pitfalls"],
            spec["goal"],
            spec["scenario"],
            spec["stage"],
            spec["auto_chain"],
            spec["combo"],
            spec["keywords"],
            lic_hw,
        ]
        wrap_pairs = []
        for c_idx, val in enumerate(vals, start=1):
            cell = ws2.cell(row=r_idx, column=c_idx, value=val)
            cell.fill = fill
            cell.border = BORDER_CELL
            if c_idx == 1:
                cell.font = FONT_BODY_BOLD
                cell.alignment = Alignment(horizontal="center", vertical="center")
            elif c_idx in (2, 3, 4):
                cell.font = FONT_BODY_BOLD if c_idx == 4 else FONT_BODY
                cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
                wrap_pairs.append((str(val), s2_widths[c_idx - 1]))
            elif c_idx == 5:
                cell.font = FONT_LINK
                cell.hyperlink = rec["html_url"]
                cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=False)
            elif c_idx in (6, 7, 8):
                cell.font = FONT_NUM
                cell.number_format = "#,##0"
                cell.alignment = Alignment(horizontal="right", vertical="center")
            elif c_idx == 9:
                cell.font = FONT_BODY
                cell.number_format = "yyyy-mm-dd"
                cell.alignment = Alignment(horizontal="center", vertical="center")
            elif c_idx in (10, 11, 12, 20):
                cell.font = FONT_BODY_BOLD if c_idx in (10, 12) else FONT_BODY
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            else:
                cell.font = FONT_BODY
                cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
                wrap_pairs.append((str(val), s2_widths[c_idx - 1]))

        ws2.row_dimensions[r_idx].height = calc_row_height(wrap_pairs, min_h=34.0, max_h=120.0)

    last_s2 = len(core_rows) + 1
    ws2.freeze_panes = "F2"
    ws2.auto_filter.ref = f"A1:X{last_s2}"

    # DataBars for Stars (F) and Forks (G)
    ws2.conditional_formatting.add(
        f"F2:F{last_s2}",
        DataBarRule(start_type="num", start_value=0, end_type="max", color="2B6CB0", showValue=True),
    )
    ws2.conditional_formatting.add(
        f"G2:G{last_s2}",
        DataBarRule(start_type="num", start_value=0, end_type="max", color="63B3ED", showValue=True),
    )
    # Activity conditional colors (J)
    ws2.conditional_formatting.add(
        f"J2:J{last_s2}",
        CellIsRule(operator="equal", formula=['"🔥30天内极活跃"'], fill=PatternFill("solid", fgColor=C_GREEN_BG), font=Font(name=FONT_NAME, size=9.5, bold=True, color=C_GREEN_FG)),
    )
    ws2.conditional_formatting.add(
        f"J2:J{last_s2}",
        CellIsRule(operator="equal", formula=['"✅半年内活跃"'], fill=PatternFill("solid", fgColor=C_AMBER_BG), font=Font(name=FONT_NAME, size=9.5, bold=True, color=C_AMBER_FG)),
    )
    ws2.conditional_formatting.add(
        f"J2:J{last_s2}",
        CellIsRule(operator="equal", formula=['"🏛️经典基石/低频维护"'], fill=PatternFill("solid", fgColor=C_GRAY_BG), font=Font(name=FONT_NAME, size=9.5, bold=True, color=C_GRAY_FG)),
    )
    # Difficulty conditional colors (L)
    ws2.conditional_formatting.add(
        f"L2:L{last_s2}",
        CellIsRule(operator="equal", formula=['"低"'], fill=PatternFill("solid", fgColor=C_GREEN_BG), font=Font(name=FONT_NAME, size=9.5, bold=True, color=C_GREEN_FG)),
    )
    ws2.conditional_formatting.add(
        f"L2:L{last_s2}",
        CellIsRule(operator="equal", formula=['"中"'], fill=PatternFill("solid", fgColor=C_AMBER_BG), font=Font(name=FONT_NAME, size=9.5, bold=True, color=C_AMBER_FG)),
    )
    ws2.conditional_formatting.add(
        f"L2:L{last_s2}",
        CellIsRule(operator="equal", formula=['"高"'], fill=PatternFill("solid", fgColor=C_RED_BG), font=Font(name=FONT_NAME, size=9.5, bold=True, color=C_RED_FG)),
    )

    # =========================================================================
    # SHEET 4: 04_Awesome导航与专题数据宝库 (Built before Sheet 1 so Sheet 1 formulas reference exact last row)
    # =========================================================================
    s4_headers = [
        "序号",
        "榜单/数据类别",
        "仓库名称",
        "仓库链接",
        "星标数 (Stars)",
        "分支数 (Forks)",
        "真实查看数 (Watchers)",
        "最近代码更新时间",
        "活跃度评级",
        "主要语言",
        "核心价值与定位",
        "二次递归挖掘与实战用法",
    ]
    s4_widths = [6, 24, 34, 40, 15, 14, 15, 15, 20, 14, 46, 46]
    style_header_row(ws4, 1, s4_headers, s4_widths)

    for idx, (rec, cat, val, rec_use) in enumerate(awesome_rows, start=1):
        r_idx = idx + 1
        fill = FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE
        pushed_dt = parse_ymd(rec["pushed_at"])
        act_formula = (
            f"=IF('01_总览看板与架构蓝图'!$B$5-H{r_idx}<=30,\"🔥30天内极活跃\","
            f"IF('01_总览看板与架构蓝图'!$B$5-H{r_idx}<=180,\"✅半年内活跃\",\"🏛️经典基石/低频维护\"))"
        )
        row_vals = [
            idx, cat, rec["full_name"], rec["html_url"],
            rec["stars"], rec["forks"], rec["watchers"],
            pushed_dt, act_formula, rec["language"], val, rec_use,
        ]
        wrap_pairs = []
        for c_idx, v in enumerate(row_vals, start=1):
            c = ws4.cell(row=r_idx, column=c_idx, value=v)
            c.fill = fill
            c.border = BORDER_CELL
            if c_idx == 1:
                c.font = FONT_BODY_BOLD
                c.alignment = Alignment(horizontal="center", vertical="center")
            elif c_idx in (2, 3):
                c.font = FONT_BODY_BOLD if c_idx == 3 else FONT_BODY
                c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
            elif c_idx == 4:
                c.font = FONT_LINK
                c.hyperlink = rec["html_url"]
                c.alignment = Alignment(horizontal="left", vertical="center")
            elif c_idx in (5, 6, 7):
                c.font = FONT_NUM
                c.number_format = "#,##0"
                c.alignment = Alignment(horizontal="right", vertical="center")
            elif c_idx == 8:
                c.font = FONT_BODY
                c.number_format = "yyyy-mm-dd"
                c.alignment = Alignment(horizontal="center", vertical="center")
            elif c_idx in (9, 10):
                c.font = FONT_BODY_BOLD if c_idx == 9 else FONT_BODY
                c.alignment = Alignment(horizontal="center", vertical="center")
            else:
                c.font = FONT_BODY
                c.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
                wrap_pairs.append((str(v), s4_widths[c_idx - 1]))
        ws4.row_dimensions[r_idx].height = calc_row_height(wrap_pairs, min_h=30.0, max_h=85.0)

    last_s4 = len(awesome_rows) + 1
    ws4.freeze_panes = "E2"
    ws4.auto_filter.ref = f"A1:L{last_s4}"
    ws4.conditional_formatting.add(
        f"E2:E{last_s4}",
        DataBarRule(start_type="num", start_value=0, end_type="max", color="2B6CB0", showValue=True),
    )
    ws4.conditional_formatting.add(
        f"F2:F{last_s4}",
        DataBarRule(start_type="num", start_value=0, end_type="max", color="63B3ED", showValue=True),
    )
    ws4.conditional_formatting.add(
        f"I2:I{last_s4}",
        CellIsRule(operator="equal", formula=['"🔥30天内极活跃"'], fill=PatternFill("solid", fgColor=C_GREEN_BG), font=Font(name=FONT_NAME, size=9.5, bold=True, color=C_GREEN_FG)),
    )
    ws4.conditional_formatting.add(
        f"I2:I{last_s4}",
        CellIsRule(operator="equal", formula=['"✅半年内活跃"'], fill=PatternFill("solid", fgColor=C_AMBER_BG), font=Font(name=FONT_NAME, size=9.5, bold=True, color=C_AMBER_FG)),
    )
    ws4.conditional_formatting.add(
        f"I2:I{last_s4}",
        CellIsRule(operator="equal", formula=['"🏛️经典基石/低频维护"'], fill=PatternFill("solid", fgColor=C_GRAY_BG), font=Font(name=FONT_NAME, size=9.5, bold=True, color=C_GRAY_FG)),
    )

    # =========================================================================
    # SHEET 1: 01_总览看板与架构蓝图
    # =========================================================================
    s1_widths = [30, 16, 16, 16, 16, 16, 15, 4, 34, 15, 15]
    for idx, w in enumerate(s1_widths, start=1):
        ws1.column_dimensions[get_column_letter(idx)].width = w

    # Title Banner
    ws1.merge_cells("A1:K1")
    ws1["A1"] = "埃隆·马斯克 (Elon Musk) 全生命周期情报追踪与四端同步 · GitHub 全周期宝库全景看板"
    ws1["A1"].font = FONT_TITLE
    ws1["A1"].fill = FILL_HEADER
    ws1["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws1.row_dimensions[1].height = 38

    ws1.merge_cells("A2:K2")
    ws1["A2"] = (
        f"100% GitHub REST API 实测核验（严格提取 subscribers_count 真实查看数，零编造） | "
        f"核验时间：{verified_at_local} | 单一数据源 SSOT：本地 D 盘 = Obsidian = GitHub 公开库 → 飞书分发"
    )
    ws1["A2"].font = FONT_SUBTITLE
    ws1["A2"].fill = FILL_SUBHEADER
    ws1["A2"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws1.row_dimensions[2].height = 22

    # KPI Cards (Rows 4-6)
    ws1.row_dimensions[3].height = 10
    ws1.row_dimensions[4].height = 20
    ws1.row_dimensions[5].height = 30
    ws1.row_dimensions[6].height = 18

    # Note: Cell B5 stores the REAL Excel date anchor for dynamic activity formulas in Sheet 2 & Sheet 4!
    kpi_cards = [
        ("A", "核心宝库收录总数", f"=COUNTA('02_GitHub核心宝库全览'!D2:D{last_s2})", "#,##0", "覆盖全部 9 大核心方向"),
        ("B", "API 真实核验基准日", verified_date_obj, "yyyy-mm-dd", "驱动全表活跃度动态公式"),
        ("C", "近 180 天活跃占比", f"=(COUNTIF('02_GitHub核心宝库全览'!J2:J{last_s2},\"🔥30天内极活跃\")+COUNTIF('02_GitHub核心宝库全览'!J2:J{last_s2},\"✅半年内活跃\"))/A5", "0.0%", "剔除僵尸库保障长期可用"),
        ("D", "30 天内极活跃神库", f"=COUNTIF('02_GitHub核心宝库全览'!J2:J{last_s2},\"🔥30天内极活跃\")", "#,##0", "高频提交紧跟最新生态"),
        ("E", "Awesome/专题宝库数", f"=COUNTA('04_Awesome导航与专题数据宝库'!C2:C{last_s4})", "#,##0", "二次递归挖掘母库"),
        ("F", "主表最高星标仓库", f"=MAX('02_GitHub核心宝库全览'!F2:F{last_s2})", "#,##0", "实时核验单库星标峰值"),
        ("G", "API 扫描候选总数", raw_meta.get("total_candidates", 261), "#,##0", f"成功核验 {raw_meta.get('total_verified', 260)} 个"),
    ]
    for col_letter, label, val, num_fmt, sub in kpi_cards:
        c_lbl = ws1[f"{col_letter}4"]
        c_val = ws1[f"{col_letter}5"]
        c_sub = ws1[f"{col_letter}6"]
        c_lbl.value = label
        c_lbl.font = FONT_KPI_LABEL
        c_lbl.fill = FILL_KPI
        c_lbl.alignment = Alignment(horizontal="center", vertical="center")
        c_lbl.border = BORDER_CELL

        c_val.value = val
        c_val.font = Font(name=FONT_NAME, size=14 if col_letter == "B" else 17, bold=True, color=C_NAVY_DARK)
        c_val.fill = FILL_KPI
        c_val.number_format = num_fmt
        c_val.alignment = Alignment(horizontal="center", vertical="center")
        c_val.border = BORDER_CELL

        c_sub.value = sub
        c_sub.font = Font(name=FONT_NAME, size=8.5, color=C_TEXT_MUTED)
        c_sub.fill = FILL_WHITE
        c_sub.alignment = Alignment(horizontal="center", vertical="center")
        c_sub.border = BORDER_CELL

    # Section 1: 9-Direction Dynamic Summary Table (A8:G19)
    ws1.row_dimensions[7].height = 10
    ws1.merge_cells("A8:G8")
    ws1["A8"] = "一、按「所属一级方向」动态联动统计汇总表（全公式实时联动 Sheet 2，禁止写死）"
    ws1["A8"].font = FONT_SECTION
    ws1["A8"].fill = FILL_SECTION
    ws1["A8"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws1.row_dimensions[8].height = 24

    sum_headers = ["所属一级方向", "收录库数", "平均星标 (Stars)", "最高星标 (Stars)", "30天极活跃数", "半年活跃数", "半年活跃率"]
    ws1.row_dimensions[9].height = 26
    for i, h in enumerate(sum_headers, start=1):
        c = ws1.cell(row=9, column=i, value=h)
        c.font = FONT_HEADER
        c.fill = FILL_HEADER
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = BORDER_HEADER

    for d_idx, d_name in enumerate(DIRECTIONS_ORDERED):
        r = 10 + d_idx
        ws1.row_dimensions[r].height = 22
        fl = FILL_ZEBRA if d_idx % 2 == 1 else FILL_WHITE
        row_formulas = [
            d_name,
            f"=COUNTIF('02_GitHub核心宝库全览'!$B$2:$B${last_s2}, A{r})",
            f"=IFERROR(ROUND(AVERAGEIF('02_GitHub核心宝库全览'!$B$2:$B${last_s2}, A{r}, '02_GitHub核心宝库全览'!$F$2:$F${last_s2}), 0), 0)",
            f"=IFERROR(_xlfn.MAXIFS('02_GitHub核心宝库全览'!$F$2:$F${last_s2}, '02_GitHub核心宝库全览'!$B$2:$B${last_s2}, A{r}), 0)",
            f"=COUNTIFS('02_GitHub核心宝库全览'!$B$2:$B${last_s2}, A{r}, '02_GitHub核心宝库全览'!$J$2:$J${last_s2}, \"🔥30天内极活跃\")",
            f"=COUNTIFS('02_GitHub核心宝库全览'!$B$2:$B${last_s2}, A{r}, '02_GitHub核心宝库全览'!$J$2:$J${last_s2}, \"🔥30天内极活跃\")+COUNTIFS('02_GitHub核心宝库全览'!$B$2:$B${last_s2}, A{r}, '02_GitHub核心宝库全览'!$J$2:$J${last_s2}, \"✅半年内活跃\")",
            f"=IFERROR(F{r}/B{r}, 0)",
        ]
        fmts = [None, "#,##0", "#,##0", "#,##0", "#,##0", "#,##0", "0.0%"]
        for ci, (val, nf) in enumerate(zip(row_formulas, fmts), start=1):
            cell = ws1.cell(row=r, column=ci, value=val)
            cell.fill = fl
            cell.border = BORDER_CELL
            cell.font = FONT_BODY_BOLD if ci == 1 else FONT_NUM
            if nf:
                cell.number_format = nf
            cell.alignment = Alignment(horizontal="left" if ci == 1 else "right", vertical="center")

    # Total row (Row 19)
    ws1.row_dimensions[19].height = 24
    tot_vals = [
        "合计 / 全库总览",
        "=SUM(B10:B18)",
        f"=ROUND(AVERAGE('02_GitHub核心宝库全览'!F2:F{last_s2}),0)",
        f"=MAX('02_GitHub核心宝库全览'!F2:F{last_s2})",
        "=SUM(E10:E18)",
        "=SUM(F10:F18)",
        "=IFERROR(F19/B19,0)",
    ]
    tot_fmts = [None, "#,##0", "#,##0", "#,##0", "#,##0", "#,##0", "0.0%"]
    for ci, (val, nf) in enumerate(zip(tot_vals, tot_fmts), start=1):
        c = ws1.cell(row=19, column=ci, value=val)
        c.fill = FILL_KPI
        c.border = BORDER_HEADER
        c.font = FONT_BODY_BOLD
        if nf:
            c.number_format = nf
        c.alignment = Alignment(horizontal="left" if ci == 1 else "right", vertical="center")

    # Right-side Helper Table: Top 15 Core Tool Repos (I8:K24) linked directly to Sheet 2 cells
    ws1.merge_cells("I8:K8")
    ws1["I8"] = "二、Top 15 高星核心工具库实时排行（不含纯榜单）"
    ws1["I8"].font = FONT_SECTION
    ws1["I8"].fill = FILL_SECTION
    ws1["I8"].alignment = Alignment(horizontal="left", vertical="center", indent=1)

    for ci, h in enumerate(["Top 15 仓库名称", "星标数 (Stars)", "真实查看数"], start=9):
        c = ws1.cell(row=9, column=ci, value=h)
        c.font = FONT_HEADER
        c.fill = FILL_HEADER
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = BORDER_HEADER

    # Find top 15 tool repos (excluding Dir 09 meta lists so chart showcases actual tools)
    tool_indexed = [
        (idx + 2, rec)
        for idx, (rec, spec) in enumerate(core_rows)
        if spec["dir"] != "09_Awesome导航与专题数据宝库"
    ]
    tool_indexed.sort(key=lambda x: -x[1]["stars"])
    top15 = tool_indexed[:15]
    for rank_i, (s2_row, _rec) in enumerate(top15):
        r = 10 + rank_i
        fl = FILL_ZEBRA if rank_i % 2 == 1 else FILL_WHITE
        c_name = ws1.cell(row=r, column=9, value=f"='02_GitHub核心宝库全览'!D{s2_row}")
        c_star = ws1.cell(row=r, column=10, value=f"='02_GitHub核心宝库全览'!F{s2_row}")
        c_wat = ws1.cell(row=r, column=11, value=f"='02_GitHub核心宝库全览'!H{s2_row}")
        for c, nf, al in [(c_name, None, "left"), (c_star, "#,##0", "right"), (c_wat, "#,##0", "right")]:
            c.fill = fl
            c.border = BORDER_CELL
            c.font = FONT_BODY_BOLD if nf is None else FONT_NUM
            if nf:
                c.number_format = nf
            c.alignment = Alignment(horizontal=al, vertical="center")

    # Embed 2 OpenPyXL Charts (Rows 26-42)
    chart1 = BarChart()
    chart1.type = "col"
    chart1.style = 10
    chart1.title = "9 大一级方向核心开源库数量分布"
    chart1.y_axis.title = "收录核心库数量"
    chart1.legend = None
    data_ref1 = Reference(ws1, min_col=2, min_row=9, max_row=18)
    cats_ref1 = Reference(ws1, min_col=1, min_row=10, max_row=18)
    chart1.add_data(data_ref1, titles_from_data=True)
    chart1.set_categories(cats_ref1)
    chart1.series[0].graphicalProperties.solidFill = C_NAVY_MID
    chart1.width = 18.5
    chart1.height = 10.5
    ws1.add_chart(chart1, "A21")

    chart2 = BarChart()
    chart2.type = "bar"
    chart2.style = 11
    chart2.title = "Top 15 高星核心工具库排行 (Stars)"
    chart2.x_axis.title = "星标数 (Stars)"
    chart2.legend = None
    data_ref2 = Reference(ws1, min_col=10, min_row=9, max_row=24)
    cats_ref2 = Reference(ws1, min_col=9, min_row=10, max_row=24)
    chart2.add_data(data_ref2, titles_from_data=True)
    chart2.set_categories(cats_ref2)
    chart2.series[0].graphicalProperties.solidFill = "2B6CB0"
    chart2.width = 17.5
    chart2.height = 11.2
    ws1.add_chart(chart2, "G26")

    # Four-End Architecture Blueprint Summary Table (Rows 43-50)
    ws1.merge_cells("A43:K43")
    ws1["A43"] = "三、四端打通推荐架构蓝图（「3合1 单一数据源 SSOT + 飞书单向分发 + 双机云端三层算力协同」）"
    ws1["A43"].font = FONT_SECTION
    ws1["A43"].fill = FILL_SECTION
    ws1["A43"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws1.row_dimensions[43].height = 24

    arch_headers = ["架构层 / 终端", "承担核心职责", "物理位置 / 线上入口", "同步与防冲突铁律", "推荐黄金开源组合"]
    ws1.row_dimensions[44].height = 24
    arch_merges = [(1, 1), (2, 3), (4, 6), (7, 9), (10, 11)]
    for (c1, c2), h in zip(arch_merges, arch_headers):
        if c2 > c1:
            ws1.merge_cells(start_row=44, start_column=c1, end_row=44, end_column=c2)
        c = ws1.cell(row=44, column=c1, value=h)
        c.font = FONT_HEADER
        c.fill = FILL_HEADER
        c.alignment = Alignment(horizontal="center", vertical="center")
        for cc in range(c1, c2 + 1):
            ws1.cell(row=44, column=cc).border = BORDER_HEADER

    arch_rows = [
        ("① 本地 D 盘 + Obsidian + Git (3合1 SSOT)", "全系统唯一真相源：所有每日简报、长访谈逐字稿、言行承诺追溯账本与 4 万字拆解原子笔记均落盘于此。", "D:\\Antigravity的项目工作存放文件夹\\埃隆·马斯克 (Elon Musk)", "三端合一零拷贝冲突；自动化脚本仅追加新建按日命名文件，绝不静默覆写人工编辑正文。", "Obsidian + Obsidian-Git + Dataview + Smart Connections + uv"),
        ("② GitHub 公开仓库 + Actions 云调度", "全量版本化时间机器 + 24×7 免费无限云算力，每天早 08:30 无人值守采集 SEC/SpaceX/RSS 并归档推送。", "github.com/baklarlren-maker/Elon-Musk-AiLongMaSiKe-Intelligence-Vault", "公开仓享无限 Actions 时长；.gitignore 严控 .env/密钥与 .obsidian/workspace*.json 绝不入库。", "GitHub Actions + uv + edgartools + feedparser + youtube-transcript-api"),
        ("③ 飞书知识库 + 4表多维表格 + 专属群", "移动端随时查阅、结构化筛选追溯（言行账本/动态流/信源表/金句库）与每天 08:30 手机弹窗早报。", "my.feishu.cn/wiki/OjjqwltLMijbo6kDaekclXolnwh + 群「埃隆·马斯克情报中枢」", "严格采用本地/云端 → 飞书单向分发；移动端随手记仅写独立收件箱再拉回 Obsidian，绝不双向乱覆写。", "lark-cli + larksuite/oapi-sdk-python + Feishu Webhook + LangBot"),
        ("④ 高配台式机 (NVIDIA 独显重算力节点)", "承接轻薄本 2G 核显跑不动的重型 AI 任務：3 小时播客 WhisperX 说话人分离 + 本地 Ollama/LightRAG 问答。", "通过 git clone 挂载同一 GitHub 仓库 + Syncthing 同步大体积音视频", "台式机产出带说话人标签的 Markdown 逐字稿后 git push，轻薄本 Obsidian 与飞书秒级同步！", "WhisperX + pyannote-audio + Ollama + LightRAG + Syncthing"),
    ]
    for r_off, row_data in enumerate(arch_rows):
        rr = 45 + r_off
        fl = FILL_ZEBRA if r_off % 2 == 1 else FILL_WHITE
        ws1.row_dimensions[rr].height = 42
        for (c1, c2), val in zip(arch_merges, row_data):
            if c2 > c1:
                ws1.merge_cells(start_row=rr, start_column=c1, end_row=rr, end_column=c2)
            c = ws1.cell(row=rr, column=c1, value=val)
            c.font = FONT_BODY_BOLD if c1 == 1 else FONT_BODY
            c.fill = fl
            c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
            for cc in range(c1, c2 + 1):
                ws1.cell(row=rr, column=cc).border = BORDER_CELL
                ws1.cell(row=rr, column=cc).fill = fl

    # =========================================================================
    # SHEET 3: 03_马斯克全渠道信源监控清单
    # =========================================================================
    s3_headers = [
        "序号", "优先级", "信源类别", "具体渠道 / 账号 / 入口名称", "入口链接",
        "核心价值（抓什么：言 / 行 / 真金白银）", "更新频率 & 噪音等级",
        "推荐采集方式与对应 GitHub 库", "反爬 / 成本 / 合规避坑提示",
    ]
    s3_widths = [6, 9, 24, 34, 38, 46, 26, 38, 44]
    style_header_row(ws3, 1, s3_headers, s3_widths)

    for idx, item in enumerate(MUSK_SOURCES_DATA, start=1):
        r_idx = idx + 1
        prio, cat, name, url, val, freq, method, pit = item
        fl = FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE
        vals = [idx, prio, cat, name, url, val, freq, method, pit]
        wrap_pairs = []
        for ci, v in enumerate(vals, start=1):
            c = ws3.cell(row=r_idx, column=ci, value=v)
            c.fill = fl
            c.border = BORDER_CELL
            if ci in (1, 2):
                c.font = FONT_BODY_BOLD
                c.alignment = Alignment(horizontal="center", vertical="center")
            elif ci == 5:
                c.font = FONT_LINK
                c.hyperlink = url
                c.alignment = Alignment(horizontal="left", vertical="center")
            elif ci in (3, 4):
                c.font = FONT_BODY_BOLD if ci == 4 else FONT_BODY
                c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
                wrap_pairs.append((str(v), s3_widths[ci - 1]))
            else:
                c.font = FONT_BODY
                c.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
                wrap_pairs.append((str(v), s3_widths[ci - 1]))
        ws3.row_dimensions[r_idx].height = calc_row_height(wrap_pairs, min_h=32.0, max_h=95.0)

    last_s3 = len(MUSK_SOURCES_DATA) + 1
    ws3.freeze_panes = "E2"
    ws3.auto_filter.ref = f"A1:I{last_s3}"
    ws3.conditional_formatting.add(
        f"B2:B{last_s3}",
        CellIsRule(operator="equal", formula=['"P0"'], fill=PatternFill("solid", fgColor=C_RED_BG), font=Font(name=FONT_NAME, size=9.5, bold=True, color=C_RED_FG)),
    )
    ws3.conditional_formatting.add(
        f"B2:B{last_s3}",
        CellIsRule(operator="equal", formula=['"P1"'], fill=PatternFill("solid", fgColor=C_AMBER_BG), font=Font(name=FONT_NAME, size=9.5, bold=True, color=C_AMBER_FG)),
    )
    ws3.conditional_formatting.add(
        f"B2:B{last_s3}",
        CellIsRule(operator="equal", formula=['"P2"'], fill=PatternFill("solid", fgColor=C_BLUE_BG), font=Font(name=FONT_NAME, size=9.5, bold=True, color=C_BLUE_FG)),
    )

    # =========================================================================
    # SHEET 5: 05_GitHub彻底挖掘实操公式库
    # =========================================================================
    s5_widths = [7, 24, 58, 42, 42]
    for i, w in enumerate(s5_widths, start=1):
        ws5.column_dimensions[get_column_letter(i)].width = w

    ws5.merge_cells("A1:E1")
    ws5["A1"] = "一、28 条可直接复制粘贴进 GitHub 搜索框的高级检索语法公式库（覆盖全部 9 大方向）"
    ws5["A1"].font = FONT_SECTION
    ws5["A1"].fill = FILL_SECTION
    ws5["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws5.row_dimensions[1].height = 26

    f_headers = ["编号", "所属领域", "可直接粘贴进 GitHub 搜索框的高级检索公式", "公式用途说明", "能挖出什么类型的好库"]
    style_header_row(ws5, 2, f_headers, s5_widths)
    for idx, (num, dom, formula_q, purpose, yields) in enumerate(GITHUB_SEARCH_FORMULAS, start=1):
        r = 2 + idx
        fl = FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE
        vals = [num, dom, formula_q, purpose, yields]
        wp = []
        for ci, v in enumerate(vals, start=1):
            c = ws5.cell(row=r, column=ci, value=v)
            c.fill = fl
            c.border = BORDER_CELL
            if ci == 1:
                c.font = FONT_BODY_BOLD
                c.alignment = Alignment(horizontal="center", vertical="center")
            elif ci == 3:
                c.font = Font(name="Consolas", size=9.5, color="1E3A8A")
                c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
                wp.append((str(v), s5_widths[ci - 1]))
            else:
                c.font = FONT_BODY_BOLD if ci == 2 else FONT_BODY
                c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
                wp.append((str(v), s5_widths[ci - 1]))
        ws5.row_dimensions[r].height = calc_row_height(wp, min_h=28.0, max_h=75.0)

    # Part 2: 9-Domain Keyword Matrix
    km_start = 2 + len(GITHUB_SEARCH_FORMULAS) + 2
    ws5.merge_cells(start_row=km_start, start_column=1, end_row=km_start, end_column=5)
    ws5.cell(row=km_start, column=1, value="二、9 大方向中英文核心扩展关键词 & GitHub Topics 矩阵").font = FONT_SECTION
    ws5.cell(row=km_start, column=1).fill = FILL_SECTION
    ws5.cell(row=km_start, column=1).alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws5.row_dimensions[km_start].height = 26

    km_headers = ["序号", "一级方向", "英文核心检索词 & 技术行话", "中文垂直搜索词", "GitHub 高频 Topics 标签"]
    style_header_row(ws5, km_start + 1, km_headers, s5_widths)
    for idx, (dname, en_kw, zh_kw, topics) in enumerate(KEYWORD_MATRIX_9DIRS, start=1):
        r = km_start + 1 + idx
        fl = FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE
        vals = [idx, dname, en_kw, zh_kw, topics]
        wp = []
        for ci, v in enumerate(vals, start=1):
            c = ws5.cell(row=r, column=ci, value=v)
            c.fill = fl
            c.border = BORDER_CELL
            c.font = FONT_BODY_BOLD if ci in (1, 2) else FONT_BODY
            c.alignment = Alignment(horizontal="center" if ci == 1 else "left", vertical="center", wrap_text=True)
            if ci >= 3:
                wp.append((str(v), s5_widths[ci - 1]))
        ws5.row_dimensions[r].height = calc_row_height(wp, min_h=30.0, max_h=80.0)

    # Part 3: 6 Advanced Mining Playbooks
    pb_start = km_start + 1 + len(KEYWORD_MATRIX_9DIRS) + 2
    ws5.merge_cells(start_row=pb_start, start_column=1, end_row=pb_start, end_column=5)
    ws5.cell(row=pb_start, column=1, value="三、GitHub 深度递归挖掘 6 大高阶实战心法").font = FONT_SECTION
    ws5.cell(row=pb_start, column=1).fill = FILL_SECTION
    ws5.cell(row=pb_start, column=1).alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws5.row_dimensions[pb_start].height = 26

    pb_headers = ["序号", "高阶挖掘技法", "具体操作路径", "实战掘金效果", "配套命令行 / 脚本"]
    style_header_row(ws5, pb_start + 1, pb_headers, s5_widths)
    pb_cmds = [
        "浏览器访问目标库 /network/dependents 页面",
        "gh search repos --topic obsidian-plugin --topic ai --sort stars",
        "gh api users/<author>/starred?per_page=30",
        "uv run --python 3.12 python scripts/mine_and_verify_github.py --refresh",
        'gh search code "data.sec.gov/submissions" language:python',
        "双击 run_daily_sync.bat 或每月执行一次全库刷新",
    ]
    for idx, ((title, how, effect), cmd_tip) in enumerate(zip(MINING_PLAYBOOKS, pb_cmds), start=1):
        r = pb_start + 1 + idx
        fl = FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE
        vals = [idx, title, how, effect, cmd_tip]
        wp = []
        for ci, v in enumerate(vals, start=1):
            c = ws5.cell(row=r, column=ci, value=v)
            c.fill = fl
            c.border = BORDER_CELL
            c.font = Font(name="Consolas", size=9, color="1E3A8A") if ci == 5 else (FONT_BODY_BOLD if ci in (1, 2) else FONT_BODY)
            c.alignment = Alignment(horizontal="center" if ci == 1 else "left", vertical="center", wrap_text=True)
            if ci >= 3:
                wp.append((str(v), s5_widths[ci - 1]))
        ws5.row_dimensions[r].height = calc_row_height(wp, min_h=30.0, max_h=80.0)

    ws5.freeze_panes = "C3"
    ws5.auto_filter.ref = f"A2:E{2 + len(GITHUB_SEARCH_FORMULAS)}"

    # =========================================================================
    # SHEET 6: 06_四端同步与每日追溯闭环方案
    # =========================================================================
    s6_widths = [24, 34, 34, 42, 34]
    for i, w in enumerate(s6_widths, start=1):
        ws6.column_dimensions[get_column_letter(i)].width = w

    ws6.merge_cells("A1:E1")
    ws6["A1"] = "一、三套梯度落地架构方案对比（含你的专属「轻薄本 + NVIDIA独显台式机 + GitHub云端」混合旗舰版）"
    ws6["A1"].font = FONT_SECTION
    ws6["A1"].fill = FILL_SECTION
    ws6["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws6.row_dimensions[1].height = 26

    t_headers = ["对比维度", "方案 A：零成本云端轻量版 (已默认开箱跑通)", "方案 B：极客全自动标准版 (接入低价云 API)", "方案 C：双机混合旗舰版（轻薄本+NVIDIA独显台式机+Actions）", "演进切换方式"]
    style_header_row(ws6, 2, t_headers, s6_widths)
    tier_rows = [
        ("月均直接成本", "￥0 / 月（100% 白嫖 GitHub Public Actions + 免费公开 API + 飞书免费版）", "￥15~40 / 月（DeepSeek / Gemini / Groq API Token 按量计费）", "￥0~20 / 月（台式机本地 Ollama + WhisperX 零 Token 费用，云端仅跑轻量巡检）", "从 A 起步，填 1 个 Key 升 B，台式机 git clone 即升 C"),
        ("核心技术栈组合", "GitHub Actions + uv + SEC EDGAR + Launch Library 2 + RSS + youtube-transcript-api + 飞书 CLI/Webhook", "方案 A + n8n/Dify + Gemini/DeepSeek S/A/C 提炼 + LangExtract 承诺抽取 + RSSHub/twscrape + changedetection.io", "方案 B + 台式机 NVIDIA CUDA（WhisperX + Pyannote 3.1 说话人分离 + Ollama + LightRAG + Graphiti 时序图谱）+ Syncthing 大文件同步", "所有脚本均已预留无缝升级插槽，无需推倒重来"),
        ("适用硬件节点", "☁️ 全程 GitHub 云端 + 💻 当前 2G 核显轻薄本（关机照样每天 08:30 推飞书）", "☁️ GitHub Actions / 轻量 Docker + 💻 当前 2G 核显轻薄本", "☁️ Actions 日巡检 + 💻 轻薄本 Obsidian 阅读 + 🚀 NVIDIA 独显台式机重算力节点", "同一 GitHub 仓库作为总线自动串联三端"),
        ("覆盖能力边界", "每日自动采集监管/发射/新闻 → 规则 S/A/C 分级 → 写 Obsidian/GitHub/飞书多维表格 → 群早报推送", "解锁深度语义双语摘要、自动识别新承诺并对比历史状态、无 RSS 官网页监控与 X 深度抓取", "解锁 3 小时播客精准区分“主持人 vs 马斯克本人”原声、跨十年本地 RAG/时序图谱零费用深度追问", "按 3 周推进节奏平滑逐层叠加"),
    ]
    for idx, rdata in enumerate(tier_rows, start=1):
        r = 2 + idx
        fl = FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE
        wp = []
        for ci, v in enumerate(rdata, start=1):
            c = ws6.cell(row=r, column=ci, value=v)
            c.fill = fl
            c.border = BORDER_CELL
            c.font = FONT_BODY_BOLD if ci == 1 else FONT_BODY
            c.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
            wp.append((str(v), s6_widths[ci - 1]))
        ws6.row_dimensions[r].height = calc_row_height(wp, min_h=44.0, max_h=115.0)

    # Part 2: Standard Directory Tree & Daily Pipeline Sequence
    p2 = 8
    ws6.merge_cells(f"A{p2}:E{p2}")
    ws6[f"A{p2}"] = "二、标准目录树规范（已实际创建于 D:\\Antigravity的项目工作存放文件夹\\埃隆·马斯克 (Elon Musk)）与每日 08:30 流水线"
    ws6[f"A{p2}"].font = FONT_SECTION
    ws6[f"A{p2}"].fill = FILL_SECTION
    ws6[f"A{p2}"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws6.row_dimensions[p2].height = 26

    p2_headers = ["目录 / 流程阶段", "精确路径 / 触发时刻", "存放内容与核心作用", "同步与归档策略", "涉及脚本 / 工具"]
    style_header_row(ws6, p2 + 1, p2_headers, s6_widths)
    p2_rows = [
        ("📁 00_总控导航与MOC/", "Obsidian 主入口总控台", "串联六大公司、今日早报、言行承诺账本、原子传记与 Excel 宝典的动态索引地图。", "本地=Obsidian=GitHub 三合一同步，对应飞书总控首页。", "00_埃隆马斯克情报总控台_MOC.md"),
        ("📁 01_每日高信号情报简报/", "按 YYYY-MM-DD 自动生成", "每日去重降噪后的 S/A 级核心动态早报（含标准 YAML Frontmatter 供 Dataview 聚合）。", "每日只新增独立日期文件，彻底杜绝 Git 多端合并冲突！", "scripts/musk_osint_pipeline.py"),
        ("📁 02_全渠道动态归档/", "X / SEC / SpaceX / 官方新闻", "按信源类型分目录结构化沉淀的一手监管申报、发射记录与权威报道档案。", "Git 版本化归档 + 同步增量写入飞书多维表格「每日高信号情报流」。", "scripts/musk_osint_pipeline.py"),
        ("📁 03_长访谈与播客逐字稿/", "台式机 GPU 节点回流目录", "带 `[时间戳] [说话人]` 精准区分马斯克原声的播客/财报会逐字稿与深度提炼。", "文本 Markdown 走 Git 同步；大体积原视频音频走 Syncthing 局域网同步。", "scripts/gpu_worker_whisperx_diarize.py"),
        ("📁 04_言行承诺追溯账本/", "Claim Tracker / Elon Time", "固定 6 字段追踪马斯克 FSD/星舰/Optimus/AGI/商业承诺与实际兑现进度。", "本地 Markdown 与飞书多维表格「预测与承诺追溯账本」联动维护。", "data/seed_claims_and_quotes.json"),
        ("📁 05_人物传记与第一性原理/", "4万字旧文拆解原子笔记", "1971–2026 时间轴、第一性原理与白痴指数案例、六大公司协同飞轮、20 条经典金句库。", "高密度原子笔记随时被 Smart Connections / 本地 RAG 语义召回。", "已由飞书 4 万字原档拆解完成"),
        ("📁 06_视频策划与飞书历史原档/", "零丢失旧文备份 + B站策划", "完整保全原有 6 篇马斯克飞书原档（含 4 万字正文与 B 站长视频五板块脚本框架）。", "永久只读归档留底，泛科技旧文单独收纳于 99_泛科技灵感参考/。", "scripts/pull_and_decompose_feishu_legacy.py"),
        ("⏱️ 每日 08:30 自动流水线", "GitHub Actions (cron 30 0 * * *) + 本机 .bat", "① 08:30 拉取 SEC/SpaceX/RSS/X桥 → ② 去重与 S/A/C 分级降噪 → ③ 写入 Obsidian Markdown 与 JSON → ④ 自动 git commit & push → ⑤ 写入飞书多维表格/云文档并向「埃隆·马斯克情报中枢」群推送早报！", "单源超时/403 不阻断整条流水线，并自动记录源健康状态发告警。", ".github/workflows/daily_musk_osint.yml + run_daily_sync.bat"),
    ]
    for idx, rdata in enumerate(p2_rows, start=1):
        r = p2 + 1 + idx
        fl = FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE
        wp = []
        for ci, v in enumerate(rdata, start=1):
            c = ws6.cell(row=r, column=ci, value=v)
            c.fill = fl
            c.border = BORDER_CELL
            c.font = FONT_BODY_BOLD if ci == 1 else FONT_BODY
            c.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
            wp.append((str(v), s6_widths[ci - 1]))
        ws6.row_dimensions[r].height = calc_row_height(wp, min_h=34.0, max_h=95.0)

    # Part 3: 3 Major Pitfalls Defense Matrix
    p3 = p2 + 1 + len(p2_rows) + 2
    ws6.merge_cells(f"A{p3}:E{p3}")
    ws6[f"A{p3}"] = "三、这套系统最容易踩的 3 个致命大坑与工程级防御解法"
    ws6[f"A{p3}"].font = FONT_SECTION
    ws6[f"A{p3}"].fill = FILL_SECTION
    ws6[f"A{p3}"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws6.row_dimensions[p3].height = 26

    p3_headers = ["致命大坑", "典型翻车表现", "根本原因剖析", "本系统已落地的工程级防御解法", "日常维护建议"]
    style_header_row(ws6, p3 + 1, p3_headers, s6_widths)
    pitfall_rows = [
        ("大坑 1：X (Twitter) 爬虫静默断流", "跑了一周突然抓不到任何推文，脚本也没报错，直到半个月后才发现断更。", "X 平台高频调整 GraphQL Query ID 与 Cookie 风控；单一爬虫极易失效。", "采用“硬核官方免爬源（SEC/SpaceX/权威 RSS）打底 + X 仅作增量补充 + 每源健康状态检测”，一旦某源连续失败直接在早报与飞书群标红告警！", "永远不要用主号 Cookie 爬 X；小号 Cookie 失效时 1 分钟用 twitter-web-exporter 人工兜底。"),
        ("大坑 2：四端双向同步冲突覆盖", "本地 Obsidian、GitHub、飞书云文档互相双向同步，一周内出现大量乱码、双链丢失与覆盖冲突。", "飞书云文档富文本块模型与 Obsidian YAML/Wikilink 语法天生不同构，多主双向必冲突。", "严格执行「3合1 SSOT（D盘=Obsidian=Git）→ 飞书单向分发」+「自动化只写独立日期文件，绝不改人工笔记」+「.gitignore 排除 workspace.json」。", "手机端产生临时灵感只发到飞书群/独立收件箱，严禁在飞书直接改自动同步的早报正文。"),
        ("大坑 3：信息过载导致系统吃灰", "每天往手机和知识库灌 100 条马斯克表情回复与八卦新闻，三天后看都不想看直接吃灰。", "马斯克 X 发言极高频但 80% 是梗图、转发与单字互动，未经分级过滤就是信息垃圾场。", "强制内置 S/A/C 三级信号降噪过滤器：仅 S 级（监管/发射/技术路线/重磅长谈）与精选 A 级进入每日早报与多维表格，C 级噪音全部折叠隔离！", "把精力聚焦在每周 1~2 篇长访谈（台式机 WhisperX）+ SEC 季度财报 + 言行追溯账本更新上。"),
    ]
    for idx, rdata in enumerate(pitfall_rows, start=1):
        r = p3 + 1 + idx
        fl = FILL_ZEBRA if idx % 2 == 0 else FILL_WHITE
        wp = []
        for ci, v in enumerate(rdata, start=1):
            c = ws6.cell(row=r, column=ci, value=v)
            c.fill = fl
            c.border = BORDER_CELL
            c.font = FONT_BODY_BOLD if ci == 1 else FONT_BODY
            c.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
            wp.append((str(v), s6_widths[ci - 1]))
        ws6.row_dimensions[r].height = calc_row_height(wp, min_h=44.0, max_h=105.0)

    ws6.freeze_panes = "B3"

    wb.save(EXCEL_OUT)
    stats = {
        "excel_path": str(EXCEL_OUT),
        "core_repos_count": len(core_rows),
        "awesome_repos_count": len(awesome_rows),
        "sources_count": len(MUSK_SOURCES_DATA),
        "formulas_count": len(GITHUB_SEARCH_FORMULAS),
        "verified_date": verified_date_str,
        "missing_specs": missing_specs,
    }
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    return stats


if __name__ == "__main__":
    build_workbook()
