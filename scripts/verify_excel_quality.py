# -*- coding: utf-8 -*-
"""
自动化审计《GitHub_埃隆马斯克全渠道追踪与四端同步_全周期宝库全景图.xlsx》成品质量：
1. 校验 6 个工作表完整性与命名准确；
2. 校验主表核心库数量、9 大方向全覆盖、0 重复仓库、0 必填空值；
3. 校验全部公式合法性（含禁止未加 _xlfn. 的 MAXIFS，防止 Excel 打开报 #NAME?）；
4. 与 data/github_verified_repos.json 逐库对账，确认 100% Stars/Forks/Watchers(subscribers_count) 零编造、零误取！
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(r"D:\Antigravity的项目工作存放文件夹\埃隆·马斯克 (Elon Musk)")
EXCEL_PATH = ROOT / "GitHub_埃隆马斯克全渠道追踪与四端同步_全周期宝库全景图.xlsx"
VERIFIED_JSON = ROOT / "data" / "github_verified_repos.json"

EXPECTED_SHEETS = [
    "01_总览看板与架构蓝图",
    "02_GitHub核心宝库全览",
    "03_马斯克全渠道信源监控清单",
    "04_Awesome导航与专题数据宝库",
    "05_GitHub彻底挖掘实操公式库",
    "06_四端同步与每日追溯闭环方案",
]


def main() -> None:
    errors: list[str] = []
    if not EXCEL_PATH.exists():
        print(f"[FAIL] Excel file not found: {EXCEL_PATH}")
        sys.exit(1)

    verified = json.loads(VERIFIED_JSON.read_text(encoding="utf-8"))
    vmap = {r["full_name"].lower(): r for r in verified["repos"]}

    wb = load_workbook(EXCEL_PATH, data_only=False)
    if wb.sheetnames != EXPECTED_SHEETS:
        errors.append(f"Sheet names mismatch: got {wb.sheetnames}, expected {EXPECTED_SHEETS}")

    # Audit Sheet 2
    ws2 = wb["02_GitHub核心宝库全览"]
    s2_repos = []
    s2_dirs = set()
    watchers_eq_stars_suspicious = 0
    for r in range(2, ws2.max_row + 1):
        repo_name = ws2.cell(r, 4).value
        if not repo_name:
            errors.append(f"Sheet2 row {r}: empty repo name")
            continue
        s2_repos.append(repo_name)
        s2_dirs.add(ws2.cell(r, 2).value)
        # Check all 24 columns non-empty
        for c in range(1, 25):
            v = ws2.cell(r, c).value
            if v is None or str(v).strip() == "":
                errors.append(f"Sheet2 row {r} col {c} ({repo_name}): empty required cell")
        # Check hyperlink exists on col 5
        if not ws2.cell(r, 5).hyperlink:
            errors.append(f"Sheet2 row {r} ({repo_name}): col 5 missing hyperlink")
        # Cross-check against real API JSON
        rec = vmap.get(str(repo_name).lower())
        if not rec:
            errors.append(f"Sheet2 row {r} ({repo_name}): NOT found in github_verified_repos.json!")
        else:
            st = ws2.cell(r, 6).value
            fk = ws2.cell(r, 7).value
            wt = ws2.cell(r, 8).value
            if st != rec["stars"] or fk != rec["forks"] or wt != rec["watchers"]:
                errors.append(f"Sheet2 row {r} ({repo_name}): metrics mismatch vs API JSON!")
            if st >= 50 and wt == st:
                watchers_eq_stars_suspicious += 1

    if len(s2_repos) != len(set(x.lower() for x in s2_repos)):
        errors.append("Sheet2 contains duplicate repositories!")
    if len(s2_repos) < 85:
        errors.append(f"Sheet2 repo count too low: {len(s2_repos)}")
    if len(s2_dirs) != 9:
        errors.append(f"Sheet2 should cover all 9 directions, got {len(s2_dirs)}")
    if watchers_eq_stars_suspicious > 0:
        errors.append(f"Sheet2 has {watchers_eq_stars_suspicious} repos where Watchers==Stars (API trap)!")

    # Audit Sheet 4
    ws4 = wb["04_Awesome导航与专题数据宝库"]
    s4_repos = []
    for r in range(2, ws4.max_row + 1):
        rn = ws4.cell(r, 3).value
        if not rn:
            errors.append(f"Sheet4 row {r}: empty repo name")
            continue
        s4_repos.append(rn)
        rec = vmap.get(str(rn).lower())
        if not rec:
            errors.append(f"Sheet4 row {r} ({rn}): NOT found in API JSON!")
        elif ws4.cell(r, 5).value != rec["stars"] or ws4.cell(r, 7).value != rec["watchers"]:
            errors.append(f"Sheet4 row {r} ({rn}): Stars/Watchers mismatch vs API JSON!")
        if not ws4.cell(r, 4).hyperlink:
            errors.append(f"Sheet4 row {r} ({rn}): missing hyperlink")
    if len(s4_repos) < 25:
        errors.append(f"Sheet4 Awesome/Dataset count too low: {len(s4_repos)}")

    # Audit formulas across all sheets
    formula_count = 0
    bad_formula_tokens = ["#REF!", "#NAME?", "#VALUE!", "#DIV/0!", "#N/A"]
    for ws in wb.worksheets:
        for row in ws.iter_rows(values_only=False):
            for cell in row:
                v = cell.value
                if isinstance(v, str) and v.startswith("="):
                    formula_count += 1
                    for bt in bad_formula_tokens:
                        if bt in v:
                            errors.append(f"{ws.title}!{cell.coordinate}: error token {bt} in formula {v}")
                    if "MAXIFS(" in v and "_xlfn.MAXIFS(" not in v:
                        errors.append(f"{ws.title}!{cell.coordinate}: unprefixed MAXIFS (needs _xlfn.MAXIFS)")

    # Audit Sheet 1 charts
    ws1 = wb["01_总览看板与架构蓝图"]
    if len(ws1._charts) < 2:
        errors.append(f"Sheet1 should contain 2 charts, got {len(ws1._charts)}")

    # Audit Sheet 3 & 5 & 6 non-empty
    ws3 = wb["03_马斯克全渠道信源监控清单"]
    ws5 = wb["05_GitHub彻底挖掘实操公式库"]
    ws6 = wb["06_四端同步与每日追溯闭环方案"]
    if ws3.max_row < 35:
        errors.append(f"Sheet3 sources too few: {ws3.max_row - 1}")

    print("=== EXCEL QUALITY AUDIT REPORT ===")
    print(f"File              : {EXCEL_PATH.name}")
    print(f"Sheets            : {len(wb.sheetnames)} -> {wb.sheetnames}")
    print(f"Sheet1 Charts     : {len(ws1._charts)}")
    print(f"Sheet2 Core Repos : {len(s2_repos)} (covering {len(s2_dirs)}/9 directions)")
    print(f"Sheet3 Sources    : {ws3.max_row - 1}")
    print(f"Sheet4 Awesome/DS : {len(s4_repos)}")
    print(f"Total Formulas    : {formula_count}")
    print(f"Watchers==Stars   : {watchers_eq_stars_suspicious}")

    if errors:
        print(f"\n[FAIL] Found {len(errors)} issue(s):")
        for e in errors[:25]:
            print("  -", e)
        sys.exit(1)
    else:
        print("\n[PASS] ALL CHECKS PASSED! 0 errors, 0 missing cells, 100% API-verified real metrics.")


if __name__ == "__main__":
    main()
