# -*- coding: utf-8 -*-
"""
初始化本地 + Obsidian 三合一目录树、注册本机 Obsidian Vault，
并从飞书知识库空间 7592801094389173193 全量零丢失回拉现有 11 篇历史文档。
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(r"D:\Antigravity的项目工作存放文件夹\埃隆·马斯克 (Elon Musk)")
LARK_CLI = Path(r"C:\Users\56437\AppData\Roaming\npm\lark-cli.cmd")

DIRS = [
    ".obsidian",
    ".github/workflows",
    "00_总控导航与MOC",
    "01_每日高信号情报简报",
    "02_全渠道动态归档/X_动态",
    "02_全渠道动态归档/SEC_监管与财报",
    "02_全渠道动态归档/SpaceX_发射与星链",
    "02_全渠道动态归档/官方博客与新闻",
    "03_长访谈与播客逐字稿",
    "04_言行承诺追溯账本",
    "05_人物传记与第一性原理",
    "06_视频策划与飞书历史原档",
    "99_泛科技灵感参考",
    "data/attachments",
    "scripts",
]

LEGACY_DOCS = [
    # (node_token, title, target_subdir, category_tag)
    ("QzIlwTIx1ikvLwk1VNtcfkqen1d", "埃隆·马斯克 (Elon Musk)_原空间简介", "06_视频策划与飞书历史原档", "飞书历史原档"),
    ("MqcLwOmHCiVezkklgIGcTRZvnFb", "埃隆·马斯克相关信息了解提示词", "06_视频策划与飞书历史原档", "视频策划与提示词"),
    ("X0DLwg4XZi7JgMkuE4YcDn0VnQc", "埃隆·马斯克了解思路", "06_视频策划与飞书历史原档", "视频策划与研究思路"),
    ("QMuDwTQG8ieDIQkAMgtcSwEOnLd", "埃隆·马斯克内容", "06_视频策划与飞书历史原档", "核心人物素材原档"),
    ("IfB2w2ZCFi0MzskxZptckH9bnEd", "趋势提炼", "06_视频策划与飞书历史原档", "科技与生态趋势"),
    ("GNMrwTtCOiwMRokv9GncbEf5nhb", "观点预测", "06_视频策划与飞书历史原档", "观点与未来预测"),
    ("YjYZwsTxNijruLk3GYecNdsQnJg", "论文网站", "99_泛科技灵感参考", "泛科技参考"),
    ("IMiww6JiFip7a3kOOoocCO4knUc", "费米悖论", "99_泛科技灵感参考", "泛科技参考"),
    ("AzaiwLOy8iXYk0kzx0McTqZZn4f", "内容选题", "99_泛科技灵感参考", "泛科技参考"),
    ("AlEEwTTD1i9c4gkeldQcDC4rnkd", "有意思的内容", "99_泛科技灵感参考", "泛科技参考"),
    ("Wu9jwvegsigghWkjOiecSy95nDg", "Clawdbot（现在改名Moltbot）", "99_泛科技灵感参考", "泛科技参考"),
]


def ensure_dirs() -> None:
    for rel in DIRS:
        (ROOT / rel).mkdir(parents=True, exist_ok=True)
    print(f"[OK] Ensured {len(DIRS)} workspace directories under: {ROOT}")


def register_obsidian_vault() -> None:
    appdata = os.environ.get("APPDATA", "")
    if not appdata:
        print("[WARN] APPDATA env not set; skipping Obsidian registration.")
        return
    obs_cfg = Path(appdata) / "obsidian" / "obsidian.json"
    obs_cfg.parent.mkdir(parents=True, exist_ok=True)
    if obs_cfg.exists():
        data = json.loads(obs_cfg.read_text(encoding="utf-8"))
    else:
        data = {"vaults": {}}

    vaults = data.setdefault("vaults", {})
    target_path_str = str(ROOT)
    # Check if already registered (case-insensitive on Windows)
    existing_id = None
    for vid, info in vaults.items():
        if isinstance(info, dict) and str(info.get("path", "")).lower() == target_path_str.lower():
            existing_id = vid
            break

    if existing_id:
        print(f"[OK] Obsidian vault already registered: {existing_id} -> {target_path_str}")
    else:
        vid = hashlib.md5(target_path_str.encode("utf-8")).hexdigest()[:16]
        vaults[vid] = {
            "path": target_path_str,
            "ts": int(time.time() * 1000),
        }
        obs_cfg.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        print(f"[OK] Registered Obsidian vault {vid} -> {target_path_str} (total vaults: {len(vaults)})")


def sanitize_filename(name: str) -> str:
    bad = '<>:"/\\|?*'
    for ch in bad:
        name = name.replace(ch, "_")
    return name.strip()


def pull_feishu_legacy() -> list[dict]:
    results = []
    now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    for token, title, subdir, tag in LEGACY_DOCS:
        cmd = [
            str(LARK_CLI),
            "docs",
            "+fetch",
            "--doc",
            token,
            "--as",
            "user",
            "--doc-format",
            "markdown",
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if proc.returncode != 0:
            print(f"[ERROR] Failed fetching {title} ({token}): {proc.stderr.strip()}")
            continue
        payload = json.loads(proc.stdout)
        if not payload.get("ok"):
            print(f"[ERROR] API not ok for {title} ({token}): {payload}")
            continue
        doc = payload["data"]["document"]
        content = doc.get("content", "")
        rev = doc.get("revision_id", 0)
        doc_id = doc.get("document_id", "")

        fname = f"{sanitize_filename(title)}.md"
        out_path = ROOT / subdir / fname
        fm = (
            "---\n"
            f'title: "{title}"\n'
            f'source: "Feishu Wiki Legacy Archive"\n'
            f'feishu_wiki_token: "{token}"\n'
            f'feishu_doc_id: "{doc_id}"\n'
            f'feishu_url: "https://my.feishu.cn/wiki/{token}"\n'
            f"feishu_revision_id: {rev}\n"
            f'pulled_at: "{now_iso}"\n'
            f'category: "{tag}"\n'
            "tags:\n"
            "  - elon-musk\n"
            "  - feishu-legacy\n"
            f"  - {tag}\n"
            "---\n\n"
        )
        out_path.write_text(fm + content, encoding="utf-8")
        results.append(
            {
                "node_token": token,
                "doc_id": doc_id,
                "title": title,
                "subdir": subdir,
                "local_path": str(out_path.relative_to(ROOT)),
                "revision_id": rev,
                "chars": len(content),
            }
        )
        print(f"[OK] Pulled {title} ({token}) -> {out_path.relative_to(ROOT)} ({len(content)} chars, rev {rev})")

    manifest_path = ROOT / "data" / "feishu_legacy_manifest.json"
    manifest_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] Saved manifest to {manifest_path} ({len(results)} docs)")
    return results


if __name__ == "__main__":
    ensure_dirs()
    register_obsidian_vault()
    pull_feishu_legacy()
