# -*- coding: utf-8 -*-
"""
每日增量飞书同步与推送脚本（由 run_daily_sync.bat 调用）：
读取 data/latest_daily_digest.json 与 data/feishu_endpoints.json，
自动将新增 S/A 级情报写入飞书多维表格「每日高信号情报流」、在知识库发布当日早报页并推送至「埃隆·马斯克情报中枢」群。
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LARK = Path(r"C:\Users\56437\AppData\Roaming\npm\lark-cli.cmd")
ENDPOINTS_PATH = ROOT / "data" / "feishu_endpoints.json"
DIGEST_PATH = ROOT / "data" / "latest_daily_digest.json"


NODE_RUN_JS = Path(r"C:\Users\56437\AppData\Roaming\npm\node_modules\@larksuite\cli\scripts\run.js")


def run_lark(args: list[str]) -> dict:
    proc = subprocess.run(
        ["node", str(NODE_RUN_JS), *args],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    data = json.loads(proc.stdout) if proc.stdout.strip() else {"ok": False, "stderr": proc.stderr}
    if not data.get("ok"):
        print(f"[ERROR] lark-cli failed: {data}")
        sys.exit(1)
    return data


def main() -> None:
    if not ENDPOINTS_PATH.exists() or not DIGEST_PATH.exists():
        print("[ERROR] Missing feishu_endpoints.json or latest_daily_digest.json")
        sys.exit(1)

    ep = json.loads(ENDPOINTS_PATH.read_text(encoding="utf-8"))
    digest = json.loads(DIGEST_PATH.read_text(encoding="utf-8"))
    today = digest["date"]
    items = (digest.get("s_items", []) + digest.get("a_items", []))[:40]
    if not items:
        print(f"[INFO] {today} 无新增 S/A 级动态，跳过飞书写入。")
        return

    # 1. Batch insert into Bitable Table 1
    records = []
    valid_sectors = {"Tesla", "SpaceX", "xAI", "Neuralink", "Boring", "X", "SEC监管", "全生态综合"}
    for x in items:
        sec = x.get("sector", "全生态综合")
        if sec not in valid_sectors:
            sec = "全生态综合"
        records.append(
            {
                "标题": x["title"][:200],
                "日期": x.get("date", today),
                "信号等级": [x["grade"]] if x["grade"] in ("S级-战略必读", "A级-高价值动态") else ["A级-高价值动态"],
                "所属板块": [sec],
                "核心提炼摘要": x.get("summary", "")[:600],
                "信源渠道": x.get("source", ""),
                "原文链接": x.get("url", ""),
            }
        )
    tmp_rec = Path("data") / "_tmp_daily_rec.json"
    (ROOT / tmp_rec).write_text(json.dumps({"create_records": records}, ensure_ascii=False), encoding="utf-8")
    try:
        run_lark(
            [
                "base", "+record-batch-create",
                "--base-token", ep["base_token"],
                "--table-id", ep["table_ids"]["daily_intel"],
                "--json", f"@./{tmp_rec.as_posix()}",
                "--as", "user",
            ]
        )
        print(f"[OK] Synced {len(records)} items to Feishu Bitable")
    finally:
        if (ROOT / tmp_rec).exists():
            (ROOT / tmp_rec).unlink()

    # 2. Publish daily Wiki doc if not yet published today
    brief_key = f"brief_doc_{today}"
    if brief_key not in ep:
        r_bd = run_lark(
            [
                "wiki", "+node-create",
                "--parent-node-token", ep["brief_parent_token"],
                "--obj-type", "docx",
                "--title", f"{today} 马斯克全渠道高信号情报早报",
                "--as", "user",
            ]
        )
        bd_node = r_bd["data"]["node_token"]
        brief_md = (ROOT / digest["briefing_local_path"]).read_text(encoding="utf-8")
        if brief_md.startswith("---"):
            parts = brief_md.split("---", 2)
            if len(parts) == 3:
                brief_md = parts[2].strip()
        tmp_md = Path("data") / "_tmp_daily_doc.md"
        (ROOT / tmp_md).write_text(brief_md, encoding="utf-8")
        try:
            run_lark(
                [
                    "docs", "+update",
                    "--doc", bd_node,
                    "--command", "overwrite",
                    "--doc-format", "markdown",
                    "--content", f"@./{tmp_md.as_posix()}",
                    "--as", "user",
                ]
            )
        finally:
            if (ROOT / tmp_md).exists():
                (ROOT / tmp_md).unlink()
        ep[brief_key] = bd_node
        ENDPOINTS_PATH.write_text(json.dumps(ep, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[OK] Published daily Wiki briefing -> https://my.feishu.cn/wiki/{bd_node}")

    # 3. Push summary to dedicated group chat
    bt_url = f"https://my.feishu.cn/wiki/{ep['bitable_node_token']}"
    br_url = f"https://my.feishu.cn/wiki/{ep[brief_key]}"
    lines = [
        f"## 🚀 马斯克每日高信号早报｜{today}",
        f"S级必读: **{digest['counts']['s']}** 条 | A级动态: **{digest['counts']['a']}** 条",
        "",
    ]
    for i, x in enumerate(digest.get("s_items", [])[:6], 1):
        lines.append(f"{i}. **[{x['sector']}]** [{x['title']}]({x['url']})")
    lines += ["", f"📊 [打开多维表格中枢]({bt_url}) | 🗞️ [阅读完整早报]({br_url})"]
    tmp_msg = Path("data") / "_tmp_daily_msg.md"
    (ROOT / tmp_msg).write_text("\n".join(lines), encoding="utf-8")
    try:
        run_lark(
            [
                "im", "+messages-send",
                "--chat-id", ep["chat_id"],
                "--markdown", f"@./{tmp_msg.as_posix()}",
                "--as", "bot",
            ]
        )
        print(f"[OK] Pushed daily briefing to Feishu group {ep['chat_id']}")
    finally:
        if (ROOT / tmp_msg).exists():
            (ROOT / tmp_msg).unlink()


if __name__ == "__main__":
    main()
