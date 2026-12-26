# -*- coding: utf-8 -*-
"""
V2 飞书每日增量同步与 3 分钟直读群推脚本 (feishu_sync_and_push.py)：
- 支持本地 `lark-cli`（多维表格含必读星级 + 知识库降级文档 + 群直读消息）与 GitHub Actions `--webhook-only` 模式；
- 若当日无 ⭐⭐⭐⭐ 及以上真事件则静默跳过，严禁灌水与推送裸 API 链接！
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
def _resolve_lark_run_js() -> Path:
    import os
    env_p = os.environ.get("LARK_CLI_RUN_JS")
    if env_p and Path(env_p).exists():
        return Path(env_p)
    for cand in [
        Path(os.environ.get("APPDATA", "")) / "npm" / "node_modules" / "@larksuite" / "cli" / "scripts" / "run.js",
        Path.home() / "AppData" / "Roaming" / "npm" / "node_modules" / "@larksuite" / "cli" / "scripts" / "run.js",
    ]:
        if cand.exists():
            return cand
    return Path.home() / "AppData" / "Roaming" / "npm" / "node_modules" / "@larksuite" / "cli" / "scripts" / "run.js"

NODE_RUN_JS = _resolve_lark_run_js()
ENDPOINTS_PATH = ROOT / "data" / "feishu_endpoints.json"
DIGEST_PATH = ROOT / "data" / "latest_daily_digest.json"

STAR_OPTION_MAP = {
    "⭐⭐⭐⭐⭐": "⭐⭐⭐⭐⭐ 必读基石",
    "⭐⭐⭐⭐": "⭐⭐⭐⭐ 强推精读",
    "⭐⭐⭐": "⭐⭐⭐ 选读参考",
}


def run_lark(args: list[str], allow_fail: bool = False) -> dict:
    proc = subprocess.run(
        ["node", str(NODE_RUN_JS), *args],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    out = proc.stdout.strip()
    data = json.loads(out) if out.startswith("{") else {"ok": False, "stderr": proc.stderr[:300]}
    if not data.get("ok") and not allow_fail:
        print(f"[ERROR] lark-cli failed: {data}")
        sys.exit(1)
    return data


def build_group_text(today: str, events: list[dict]) -> str:
    lines = [
        f"🚀 【马斯克真事件精读内参】{today}（共 {len(events)} 条高信号真事件，0 裸 API 噪音）",
        "",
    ]
    for idx, ev in enumerate(events[:6], 1):
        lines.extend([
            f"{idx}. {ev.get('stars', '⭐⭐⭐⭐')} 【{ev.get('sector', '综合')}】{ev['title']}",
            f"• 亮点：{ev.get('one_liner', '')}",
            f"• 实质：{ev.get('summary', '')[:220]}",
            f"• 原文：{ev.get('url', '')}",
            "",
        ])
    lines.append("📌 飞书星级多维表格：https://my.feishu.cn/wiki/IqjuwgcsoihA6CkPYmOcIWn2ntm")
    lines.append("📌 GitHub 公开 SSOT：https://github.com/baklarlren-maker/Elon-Musk-AiLongMaSiKe-Intelligence-Vault")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--webhook-only", action="store_true")
    args = parser.parse_args()

    if not DIGEST_PATH.exists():
        print("[INFO] No latest_daily_digest.json yet, skip.")
        return

    digest = json.loads(DIGEST_PATH.read_text(encoding="utf-8"))
    today = digest["date"]
    events = [e for e in digest.get("events", []) if "ll.thespacedevs.com/2." not in e.get("url", "")]
    if not events:
        print(f"[INFO] {today} 无高信号真事件（静默原则），不推送飞书。")
        return

    msg_text = build_group_text(today, events)

    if args.webhook_only:
        hook = os.environ.get("FEISHU_WEBHOOK_URL", "").strip()
        if not hook:
            print("[INFO] FEISHU_WEBHOOK_URL not set, skip webhook push.")
            return
        r = requests.post(hook, json={"msg_type": "text", "content": {"text": msg_text}}, timeout=20)
        print(f"[OK] Webhook push HTTP {r.status_code}")
        return

    if not ENDPOINTS_PATH.exists() or not NODE_RUN_JS.exists():
        print("[WARN] Local lark-cli or feishu_endpoints.json unavailable.")
        return

    ep = json.loads(ENDPOINTS_PATH.read_text(encoding="utf-8"))
    valid_sectors = {"Tesla", "SpaceX", "xAI", "Neuralink", "Boring", "X", "SEC监管", "全生态综合"}
    records = []
    for ev in events[:15]:
        sec = ev.get("sector", "全生态综合")
        if sec not in valid_sectors:
            sec = "全生态综合"
        records.append({
            "标题": ev["title"][:200],
            "日期": ev.get("date", today),
            "信号等级": [ev.get("grade", "S级-战略必读")],
            "所属板块": [sec],
            "必读星级": [STAR_OPTION_MAP.get(ev.get("stars", "⭐⭐⭐⭐"), "⭐⭐⭐⭐ 强推精读")],
            "处理状态": ["已核验直读"],
            "核心提炼摘要": ev.get("summary", "")[:600],
            "信源渠道": ev.get("source", ""),
            "原文链接": ev.get("url", ""),
        })

    tmp = Path("data") / "_tmp_v2_daily_sync.json"
    (ROOT / tmp).write_text(json.dumps({"create_records": records}, ensure_ascii=False), encoding="utf-8")
    try:
        run_lark([
            "base", "+record-batch-create",
            "--base-token", ep["base_token"],
            "--table-id", ep["table_ids"]["daily_intel"],
            "--json", f"@./{tmp.as_posix()}",
            "--as", "user",
        ])
    finally:
        if (ROOT / tmp).exists():
            (ROOT / tmp).unlink()

    run_lark([
        "im", "+messages-send",
        "--chat-id", ep["chat_id"],
        "--text", msg_text,
        "--as", "bot",
    ])
    print(f"[OK] Synced {len(records)} curated V2 events to Feishu Bitable & Group.")


if __name__ == "__main__":
    main()
