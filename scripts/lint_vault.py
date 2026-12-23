# -*- coding: utf-8 -*-
"""
埃隆·马斯克 (Elon Musk) 情报库自动化写时门禁与 README 索引核验器 (lint_vault.py)
严格落地《展示形式规范-公开主页要素借鉴.md》与《内容记录与呈现SOP》：
1. YAML Frontmatter 校验：wiki/、daily/、weekly/ 下所有 .md 必须具备 7 个必填字段；
2. source_raw 溯源锚定校验：指向本地 raw/ 或 data/ 时必须文件/目录存在，指向外链时必须为合法人类可读 URL；
3. 裸 API 链接封杀校验：严禁在 wiki/、daily/、weekly/、README.md、feishu_export/ 出现 ll.thespacedevs.com/2.2.0/ 等机器 JSON 接口；
4. 反垃圾堆砌校验：wiki/ 下单篇正文超过 15,000 字符且无结构化表格/导读时发出 WARNING/ERROR，防止万字逐字稿直塞编译层；
5. 语言徽章真实性校验：扫描 README.md 中 shields.io 编程语言徽章，核对是否对应仓内真实存在的文件后缀（零虚构！）；
6. 飞书降级规范校验：扫描 feishu_export/*.md，确保零 Mermaid 代码块、零 img.shields.io 外链徽章。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REQUIRED_YAML_KEYS = {"title", "date", "category", "stars", "status", "source_raw", "tags"}
VALID_STARS = {"⭐⭐⭐⭐⭐", "⭐⭐⭐⭐", "⭐⭐⭐"}
FORBIDDEN_API_PATTERNS = [
    r"https?://ll\.thespacedevs\.com/2\.\d+\.\d+/launch/[0-9a-f-]+/?",
    r"https?://data\.sec\.gov/submissions/CIK\d+\.json",
]

# 语言徽章名 -> 允许对应的仓内真实后缀集合
LANG_BADGE_EXT_MAP = {
    "python": {".py"},
    "markdown": {".md"},
    "json": {".json"},
    "yaml": {".yml", ".yaml"},
    "html": {".html", ".htm"},
    "html5": {".html", ".htm"},
    "batch": {".bat", ".cmd"},
    "powershell": {".ps1", ".bat"},
    "bash": {".sh"},
    "shell": {".sh"},
    "javascript": {".js", ".mjs"},
    "typescript": {".ts", ".tsx"},
    "php": {".php"},
    "ruby": {".rb"},
    "c++": {".cpp", ".cc", ".hpp"},
    "rust": {".rs"},
    "go": {".go"},
    "java": {".java"},
}


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---"):
        return {}, text
    parts = re.split(r"^---\s*$", text, maxsplit=2, flags=re.M)
    if len(parts) < 3:
        return {}, text
    fm_block = parts[1]
    body = parts[2]
    data: dict[str, str] = {}
    for line in fm_block.splitlines():
        m = re.match(r"^([a-zA-Z0-9_]+)\s*:\s*(.*)$", line)
        if m:
            k = m.group(1).strip()
            v = m.group(2).strip().strip('"').strip("'")
            data[k] = v
    return data, body


def collect_real_extensions() -> set[str]:
    exts: set[str] = set()
    for p in ROOT.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(ROOT)
        if rel.parts[0] in {".git", ".obsidian", "__pycache__"} or "__pycache__" in rel.parts:
            continue
        if p.suffix:
            exts.add(p.suffix.lower())
    return exts


def check_markdown_layer(errors: list[str], warnings: list[str]) -> int:
    checked = 0
    for layer in ("wiki", "daily", "weekly"):
        base = ROOT / layer
        if not base.exists():
            continue
        for md in sorted(base.rglob("*.md")):
            checked += 1
            rel = md.relative_to(ROOT).as_posix()
            text = md.read_text(encoding="utf-8", errors="replace")
            fm, body = parse_frontmatter(text)

            # 1. YAML required keys
            missing = REQUIRED_YAML_KEYS - set(fm.keys())
            if missing:
                errors.append(f"[YAML] {rel} 缺少必填字段: {sorted(missing)}")
            else:
                if fm["stars"] not in VALID_STARS:
                    errors.append(f"[STARS] {rel} 必读星级非法: {fm['stars']!r} (仅允许 {sorted(VALID_STARS)})")
                sr = fm["source_raw"]
                if not sr:
                    errors.append(f"[SOURCE_RAW] {rel} source_raw 为空")
                elif not sr.startswith("http://") and not sr.startswith("https://"):
                    # Support semicolon/comma separated local paths
                    first_path = sr.split(";")[0].split(",")[0].strip()
                    if not (ROOT / first_path).exists():
                        errors.append(f"[SOURCE_RAW] {rel} 指向的本地证据路径不存在: {first_path}")

            # 2. Forbidden raw machine API URLs
            for pat in FORBIDDEN_API_PATTERNS:
                if re.search(pat, text):
                    errors.append(f"[RAW_API_LEAK] {rel} 含禁止展示的裸机器 API 端点 ({pat})")

            # 3. Anti-bloat guard for wiki/
            if layer == "wiki" and len(body) > 15000 and ("|" not in body or ">" not in body):
                warnings.append(f"[LENGTH] {rel} 正文达 {len(body)} 字且缺少摘要表/导读块，请确认是否应移入 raw/")

    return checked


def check_readme(errors: list[str], warnings: list[str]) -> None:
    readme = ROOT / "README.md"
    if not readme.exists():
        errors.append("[README] 根目录缺少 README.md")
        return
    text = readme.read_text(encoding="utf-8", errors="replace")

    for pat in FORBIDDEN_API_PATTERNS:
        if re.search(pat, text):
            errors.append(f"[RAW_API_LEAK] README.md 含禁止展示的裸机器 API 端点")

    # Verify language badges match actual repo extensions
    real_exts = collect_real_extensions()
    # Match shields badges like img.shields.io/badge/Python-... or /badge/-Bash-...
    for m in re.finditer(r"https://img\.shields\.io/badge/([^?\s)\"]+)", text):
        badge_path = m.group(1)
        label = badge_path.split("-")[0].strip().lower()
        if not label:
            parts = [x for x in badge_path.split("-") if x]
            label = parts[0].lower() if parts else ""
        label_clean = re.sub(r"%20|\+", " ", label).strip()
        if label_clean in LANG_BADGE_EXT_MAP:
            allowed_exts = LANG_BADGE_EXT_MAP[label_clean]
            if not (real_exts & allowed_exts):
                errors.append(
                    f"[FAKE_LANG_BADGE] README.md 标注了 '{label_clean}' 徽章，但仓内无真实文件后缀 {sorted(allowed_exts)}"
                )

    # Check required showcase elements
    for marker_name, needle in [
        ("顶部分隔条", "divider-top.svg"),
        ("底部分隔条", "divider-bottom.svg"),
        ("ASCII降级图", "```text"),
        ("Mermaid增强图", "```mermaid"),
        ("自动索引锚点", "<!-- LATEST_ISSUES_START -->"),
    ]:
        if needle not in text:
            warnings.append(f"[README_STRUCTURE] README.md 未检测到 {marker_name} ({needle})")


def check_feishu_exports(errors: list[str]) -> int:
    fdir = ROOT / "feishu_export"
    count = 0
    if not fdir.exists():
        return 0
    for md in sorted(fdir.glob("*.md")):
        count += 1
        rel = md.relative_to(ROOT).as_posix()
        text = md.read_text(encoding="utf-8", errors="replace")
        if "```mermaid" in text.lower():
            errors.append(f"[FEISHU_DEGRADE] {rel} 包含 Mermaid 代码块（飞书无法渲染，须改用 ASCII 文本图）")
        if "img.shields.io" in text:
            errors.append(f"[FEISHU_DEGRADE] {rel} 包含 shields.io 外链徽章（飞书无法渲染，须改用纯文字矩阵表）")
        for pat in FORBIDDEN_API_PATTERNS:
            if re.search(pat, text):
                errors.append(f"[RAW_API_LEAK] {rel} 含裸机器 API 端点")
    return count


def main() -> None:
    parser = argparse.ArgumentParser(description="Elon Musk OSINT Vault Lint Gate")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on any ERROR")
    args = parser.parse_args()

    errors: list[str] = []
    warnings: list[str] = []

    md_count = check_markdown_layer(errors, warnings)
    check_readme(errors, warnings)
    feishu_count = check_feishu_exports(errors)

    print("=== ELON MUSK INTELLIGENCE VAULT LINT REPORT ===")
    print(f"Checked wiki/daily/weekly docs : {md_count}")
    print(f"Checked feishu_export docs     : {feishu_count}")
    print(f"Real file extensions in repo   : {sorted(collect_real_extensions())}")
    print(f"Errors                         : {len(errors)}")
    print(f"Warnings                       : {len(warnings)}")
    for w in warnings:
        print("  WARN:", w)
    for e in errors:
        print("  ERROR:", e)

    if errors:
        print("[FAIL] Lint gate did not pass.")
        if args.strict:
            sys.exit(1)
    else:
        print("[PASS] 0 ERROR! Vault conforms to Raw/Wiki isolation & 3-end showcase rules.")


if __name__ == "__main__":
    main()
