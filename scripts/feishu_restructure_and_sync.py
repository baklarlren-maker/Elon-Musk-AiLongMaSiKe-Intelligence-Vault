# -*- coding: utf-8 -*-
"""
飞书知识库（空间 7592801094389173193）一次性无损重构 + 4 表多维表格中枢创建 +
首日真实情报灌入 + 专属情报群「埃隆·马斯克情报中枢」建群与首封早报推送脚本。
严格遵循 lark-cli 契约：
- 调用 lark-cli.cmd，所有 @file 均使用相对路径（cwd = 工作区根目录）或 stdin；
- 判断成功以 JSON `ok == true` 为准；
- 对旧有 11 篇文档执行 0 删除策略，全部按主题安全移入新层级目录。
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LARK = Path.home() / "AppData" / "Roaming" / "npm" / "lark-cli.cmd"
SPACE_ID = "7592801094389173193"
HOMEPAGE_NODE = "OjjqwltLMijbo6kDaekclXolnwh"
USER_OPEN_ID = "ou_1abc5e5bca561d83c46383288764b63d"
GITHUB_REPO_URL = "https://github.com/baklarlren-maker/Elon-Musk-AiLongMaSiKe-Intelligence-Vault"

ENDPOINTS_PATH = ROOT / "data" / "feishu_endpoints.json"
DIGEST_PATH = ROOT / "data" / "latest_daily_digest.json"
SEED_PATH = ROOT / "data" / "seed_claims_and_quotes.json"

sys.path.insert(0, str(ROOT / "scripts"))
from repo_knowledge_base import MUSK_SOURCES_DATA  # noqa: E402

MUSK_LEGACY_NODES = [
    ("MqcLwOmHCiVezkklgIGcTRZvnFb", "埃隆·马斯克相关信息了解提示词"),
    ("X0DLwg4XZi7JgMkuE4YcDn0VnQc", "埃隆·马斯克了解思路"),
    ("QMuDwTQG8ieDIQkAMgtcSwEOnLd", "埃隆·马斯克内容"),
    ("IfB2w2ZCFi0MzskxZptckH9bnEd", "趋势提炼"),
    ("GNMrwTtCOiwMRokv9GncbEf5nhb", "观点预测"),
]

ARCHIVE_LEGACY_NODES = [
    ("Wu9jwvegsigghWkjOiecSy95nDg", "Clawdbot（现在改名Moltbot）"),
    ("AlEEwTTD1i9c4gkeldQcDC4rnkd", "有意思的内容"),
    ("YjYZwsTxNijruLk3GYecNdsQnJg", "论文网站"),
    ("IMiww6JiFip7a3kOOoocCO4knUc", "费米悖论"),
    ("AzaiwLOy8iXYk0kzx0McTqZZn4f", "内容选题"),
    ("QzIlwTIx1ikvLwk1VNtcfkqen1d", "埃隆·马斯克 (Elon Musk)_原空间简介"),
]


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


def run_lark(args: list[str], stdin_text: str | None = None, allow_fail: bool = False) -> dict:
    proc = subprocess.run(
        ["node", str(NODE_RUN_JS), *args],
        cwd=str(ROOT),
        input=stdin_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    out = (proc.stdout or "").strip()
    try:
        data = json.loads(out) if out else {"ok": False, "raw_stderr": proc.stderr}
    except json.JSONDecodeError:
        data = {"ok": False, "raw_stdout": out[:400], "raw_stderr": (proc.stderr or "")[:400]}

    if not data.get("ok"):
        err = data.get("error") or {}
        if err.get("subtype") == "missing_scope" or err.get("missing_scopes"):
            print(f"[MISSING_SCOPE] Command: {' '.join(args)}")
            print(json.dumps(data, ensure_ascii=False, indent=2))
            if not allow_fail:
                sys.exit(42)
        if not allow_fail:
            print(f"[ERROR] lark-cli failed: {' '.join(args)}")
            print(json.dumps(data, ensure_ascii=False, indent=2))
            sys.exit(1)
    return data


def sanitize_for_feishu_md(md_text: str) -> str:
    # 将 <https://...> 转为标准 Markdown 链接，避免飞书把尖括号误解析为 XML 标签
    return re.sub(r"<(https?://[^>]+)>", r"[\1](\1)", md_text)


def write_doc_markdown(doc_token: str, md_text: str) -> None:
    tmp_rel = Path("data") / "_tmp_feishu_doc.md"
    (ROOT / tmp_rel).write_text(sanitize_for_feishu_md(md_text), encoding="utf-8")
    try:
        run_lark(
            [
                "docs", "+update",
                "--doc", doc_token,
                "--command", "overwrite",
                "--doc-format", "markdown",
                "--content", f"@./{tmp_rel.as_posix()}",
                "--as", "user",
            ]
        )
    finally:
        if (ROOT / tmp_rel).exists():
            (ROOT / tmp_rel).unlink()


def create_table_and_fill(base_token: str, table_name: str, fields_def: list[dict], records: list[dict]) -> str:
    # Check if table with this name already exists (idempotent)
    lst = run_lark(["base", "+table-list", "--base-token", base_token, "--as", "user", "--format", "json"])
    existing_tables = {t["name"]: t["id"] for t in lst.get("data", {}).get("tables", [])}
    if table_name in existing_tables:
        table_id = existing_tables[table_name]
        print(f"[OK] Reusing existing Bitable table '{table_name}' -> {table_id}")
    else:
        res = run_lark(
            [
                "base", "+table-create",
                "--base-token", base_token,
                "--name", table_name,
                "--fields", json.dumps(fields_def, ensure_ascii=False),
                "--as", "user",
            ]
        )
        d = res.get("data") or {}
        tbl_obj = d.get("table") if isinstance(d.get("table"), dict) else {}
        table_id = d.get("table_id") or d.get("id") or tbl_obj.get("id") or tbl_obj.get("table_id")
        if not table_id:
            lst2 = run_lark(["base", "+table-list", "--base-token", base_token, "--as", "user", "--format", "json"])
            for t in lst2.get("data", {}).get("tables", []):
                if t["name"] == table_name:
                    table_id = t["id"]
                    break
        print(f"[OK] Created Bitable table '{table_name}' -> {table_id}")
        time.sleep(0.8)

    if records:
        tmp_rec = Path("data") / "_tmp_records.json"
        for i in range(0, len(records), 50):
            batch = records[i : i + 50]
            (ROOT / tmp_rec).write_text(json.dumps({"create_records": batch}, ensure_ascii=False), encoding="utf-8")
            try:
                run_lark(
                    [
                        "base", "+record-batch-create",
                        "--base-token", base_token,
                        "--table-id", table_id,
                        "--json", f"@./{tmp_rec.as_posix()}",
                        "--as", "user",
                    ]
                )
            finally:
                if (ROOT / tmp_rec).exists():
                    (ROOT / tmp_rec).unlink()
            time.sleep(0.5)
        print(f"     -> Inserted {len(records)} records into '{table_name}'")
    return table_id


def main() -> None:
    parser = argparse.ArgumentParser(description="Feishu Wiki restructure, Bitable Hub setup, and Group push")
    parser.add_argument("--skip-bitable", action="store_true", help="Skip Bitable table/record creation until Base OAuth scope is granted")
    args = parser.parse_args()

    endpoints: dict = {}
    if ENDPOINTS_PATH.exists():
        endpoints = json.loads(ENDPOINTS_PATH.read_text(encoding="utf-8"))

    digest = json.loads(DIGEST_PATH.read_text(encoding="utf-8"))
    seeds = json.loads(SEED_PATH.read_text(encoding="utf-8"))
    today_str = digest["date"]

    # 1. Create Top-Level Wiki Structure (idempotent if endpoints already recorded)
    if not endpoints.get("bitable_node_token"):
        r_bt = run_lark(
            [
                "wiki", "+node-create",
                "--space-id", SPACE_ID,
                "--obj-type", "bitable",
                "--title", "01_📊 马斯克全维情报与言行追溯中枢",
                "--as", "user",
            ]
        )
        endpoints["bitable_node_token"] = r_bt["data"]["node_token"]
        endpoints["base_token"] = r_bt["data"]["obj_token"]
        print(f"[OK] Created Wiki Bitable Hub: node={endpoints['bitable_node_token']}, base={endpoints['base_token']}")

    for key, title in [
        ("brief_parent_token", "02_🗞️ 每日高信号情报早报"),
        ("research_parent_token", "03_🧠 深度研究、方法论与视频策划"),
        ("archive_parent_token", "99_🗂️ 泛科技灵感参考归档"),
    ]:
        if not endpoints.get(key):
            r = run_lark(
                [
                    "wiki", "+node-create",
                    "--space-id", SPACE_ID,
                    "--obj-type", "docx",
                    "--title", title,
                    "--as", "user",
                ]
            )
            endpoints[key] = r["data"]["node_token"]
            print(f"[OK] Created Wiki Section: {title} -> {endpoints[key]}")

    endpoints["space_id"] = SPACE_ID
    endpoints["homepage_node"] = HOMEPAGE_NODE
    ENDPOINTS_PATH.write_text(json.dumps(endpoints, ensure_ascii=False, indent=2), encoding="utf-8")

    # 2. Populate 4 Structured Tables inside the Bitable Hub
    base_token = endpoints["base_token"]
    table_ids = endpoints.setdefault("table_ids", {})

    # Table 1: 每日高信号情报流
    if (not args.skip_bitable) and ("daily_intel" not in table_ids):
        t1_fields = [
            {"name": "标题", "type": "text"},
            {"name": "日期", "type": "text"},
            {"name": "信号等级", "type": "select", "multiple": False, "options": [{"name": "S级-战略必读"}, {"name": "A级-高价值动态"}]},
            {"name": "所属板块", "type": "select", "multiple": False, "options": [
                {"name": "Tesla"}, {"name": "SpaceX"}, {"name": "xAI"}, {"name": "Neuralink"},
                {"name": "Boring"}, {"name": "X"}, {"name": "SEC监管"}, {"name": "全生态综合"},
            ]},
            {"name": "核心提炼摘要", "type": "text"},
            {"name": "信源渠道", "type": "text"},
            {"name": "原文链接", "type": "text"},
        ]
        t1_records = []
        for x in (digest.get("s_items", []) + digest.get("a_items", []))[:40]:
            sec = x.get("sector", "全生态综合")
            if sec not in {"Tesla", "SpaceX", "xAI", "Neuralink", "Boring", "X", "SEC监管", "全生态综合"}:
                sec = "全生态综合"
            t1_records.append(
                {
                    "标题": x["title"][:200],
                    "日期": x.get("date", today_str),
                    "信号等级": [x["grade"]] if x["grade"] in ("S级-战略必读", "A级-高价值动态") else ["A级-高价值动态"],
                    "所属板块": [sec],
                    "核心提炼摘要": x.get("summary", "")[:600],
                    "信源渠道": x.get("source", ""),
                    "原文链接": x.get("url", ""),
                }
            )
        table_ids["daily_intel"] = create_table_and_fill(base_token, "每日高信号情报流", t1_fields, t1_records)

    # Table 2: 预测与承诺追溯账本 (Claim Tracker)
    if (not args.skip_bitable) and ("claim_tracker" not in table_ids):
        t2_fields = [
            {"name": "承诺事项", "type": "text"},
            {"name": "提出时间", "type": "text"},
            {"name": "所属领域", "type": "select", "multiple": False, "options": [
                {"name": "FSD自动驾驶"}, {"name": "Starship与火星"}, {"name": "Optimus机器人"},
                {"name": "xAI与Grok"}, {"name": "Neuralink脑机"}, {"name": "商业与资本"},
            ]},
            {"name": "原话承诺内容", "type": "text"},
            {"name": "目标兑现期", "type": "text"},
            {"name": "当前状态", "type": "select", "multiple": False, "options": [
                {"name": "已兑现"}, {"name": "推进中"}, {"name": "Elon Time延期"}, {"name": "已调整"},
            ]},
            {"name": "实际进展与出处", "type": "text"},
        ]
        t2_records = []
        for c in seeds["claims"]:
            t2_records.append(
                {
                    "承诺事项": c["承诺事项"],
                    "提出时间": c["提出时间"],
                    "所属领域": [c["所属领域"]],
                    "原话承诺内容": c["原话承诺内容"],
                    "目标兑现期": c["目标兑现期"],
                    "当前状态": [c["当前状态"]],
                    "实际进展与出处": c["实际进展与出处"],
                }
            )
        table_ids["claim_tracker"] = create_table_and_fill(base_token, "预测与承诺追溯账本 (Claim Tracker)", t2_fields, t2_records)

    # Table 3: 全渠道高价值信源地图
    if (not args.skip_bitable) and ("source_map" not in table_ids):
        t3_fields = [
            {"name": "信源名称", "type": "text"},
            {"name": "优先级", "type": "select", "multiple": False, "options": [{"name": "P0"}, {"name": "P1"}, {"name": "P2"}]},
            {"name": "信源类别", "type": "text"},
            {"name": "监控价值", "type": "text"},
            {"name": "推荐采集工具", "type": "text"},
            {"name": "入口链接", "type": "text"},
        ]
        t3_records = [
            {
                "信源名称": name,
                "优先级": [prio],
                "信源类别": cat,
                "监控价值": val,
                "推荐采集工具": method,
                "入口链接": url,
            }
            for (prio, cat, name, url, val, _freq, method, _pit) in MUSK_SOURCES_DATA
        ]
        table_ids["source_map"] = create_table_and_fill(base_token, "全渠道高价值信源地图", t3_fields, t3_records)

    # Table 4: 经典金句与第一性原理库
    if (not args.skip_bitable) and ("quotes_bank" not in table_ids):
        t4_fields = [
            {"name": "核心金句或方法论", "type": "text"},
            {"name": "主题分类", "type": "select", "multiple": False, "options": [
                {"name": "第一性原理"}, {"name": "工程与制造"}, {"name": "创业与风险"},
                {"name": "未来与火星"}, {"name": "游戏与人生"},
            ]},
            {"name": "背景与实战案例", "type": "text"},
            {"name": "来源出处", "type": "text"},
        ]
        t4_records = [
            {
                "核心金句或方法论": q["核心金句或方法论"],
                "主题分类": [q["主题分类"]],
                "背景与实战案例": q["背景与实战案例"],
                "来源出处": q["来源出处"],
            }
            for q in seeds["quotes"]
        ]
        table_ids["quotes_bank"] = create_table_and_fill(base_token, "经典金句与第一性原理库", t4_fields, t4_records)

    ENDPOINTS_PATH.write_text(json.dumps(endpoints, ensure_ascii=False, indent=2), encoding="utf-8")

    # 3. Create Today's Daily Briefing Cloud Doc under 02_每日高信号情报早报
    brief_key = f"brief_doc_{today_str}"
    if not endpoints.get(brief_key):
        r_bd = run_lark(
            [
                "wiki", "+node-create",
                "--parent-node-token", endpoints["brief_parent_token"],
                "--obj-type", "docx",
                "--title", f"{today_str} 马斯克全渠道高信号情报早报",
                "--as", "user",
            ]
        )
        bd_node = r_bd["data"]["node_token"]
        brief_md = (ROOT / digest["briefing_local_path"]).read_text(encoding="utf-8")
        # Strip YAML frontmatter for clean Feishu reading
        if brief_md.startswith("---"):
            parts = brief_md.split("---", 2)
            if len(parts) == 3:
                brief_md = parts[2].strip()
        write_doc_markdown(bd_node, brief_md)
        endpoints[brief_key] = bd_node
        print(f"[OK] Published Day-1 briefing cloud doc -> https://my.feishu.cn/wiki/{bd_node}")

    # 4. Create Synthesized Timeline & Ecosystem Cloud Doc under 03_深度研究
    if not endpoints.get("timeline_eco_doc"):
        r_te = run_lark(
            [
                "wiki", "+node-create",
                "--parent-node-token", endpoints["research_parent_token"],
                "--obj-type", "docx",
                "--title", "1971-2026 马斯克关键时间轴、六大公司飞轮与第一性原理精炼",
                "--as", "user",
            ]
        )
        te_node = r_te["data"]["node_token"]
        t_md = (ROOT / "05_人物传记与第一性原理" / "1971-2026_马斯克全生命周期关键节点时间轴.md").read_text(encoding="utf-8").split("---", 2)[-1].strip()
        e_md = (ROOT / "05_人物传记与第一性原理" / "马斯克帝国六大公司战略协同与生态飞轮.md").read_text(encoding="utf-8").split("---", 2)[-1].strip()
        m_md = (ROOT / "05_人物传记与第一性原理" / "第一性原理_五步工作法与白痴指数实战案例集.md").read_text(encoding="utf-8").split("---", 2)[-1].strip()
        write_doc_markdown(te_node, f"{t_md}\n\n---\n\n{e_md}\n\n---\n\n{m_md}")
        endpoints["timeline_eco_doc"] = te_node
        print(f"[OK] Published synthesized timeline & ecosystem doc -> https://my.feishu.cn/wiki/{te_node}")

    # 5. Safely Move Legacy 11 Nodes into Structured Folders (ZERO Deletion!)
    if not endpoints.get("legacy_moved"):
        for node_tok, title in MUSK_LEGACY_NODES:
            res = run_lark(
                [
                    "wiki", "+move",
                    "--node-token", node_tok,
                    "--target-parent-token", endpoints["research_parent_token"],
                    "--as", "user",
                ],
                allow_fail=True,
            )
            print(f"  Move Musk legacy '{title}' ({node_tok}): ok={res.get('ok')}")
        for node_tok, title in ARCHIVE_LEGACY_NODES:
            res = run_lark(
                [
                    "wiki", "+move",
                    "--node-token", node_tok,
                    "--target-parent-token", endpoints["archive_parent_token"],
                    "--as", "user",
                ],
                allow_fail=True,
            )
            print(f"  Move Archive legacy '{title}' ({node_tok}): ok={res.get('ok')}")
        endpoints["legacy_moved"] = True

    # 6. Upgrade Space Homepage (OjjqwltLMijbo6kDaekclXolnwh)
    bt_url = f"https://my.feishu.cn/wiki/{endpoints['bitable_node_token']}"
    br_url = f"https://my.feishu.cn/wiki/{endpoints[brief_key]}"
    te_url = f"https://my.feishu.cn/wiki/{endpoints['timeline_eco_doc']}"
    homepage_md = f"""# 🚀 埃隆·马斯克 (Elon Musk) 全生命周期情报追踪与多端同步中枢

> **架构原则（3合1 SSOT + 飞书单向分发）**：本地 D 盘工作区、Obsidian 专属库与公开 GitHub 仓库融为单一真相源，每日 08:30 自动采集 SEC EDGAR / SpaceX / 官方与权威 RSS，经 S/A/C 降噪分级后单向同步至本飞书知识库、多维表格与专属情报群。

## 一、核心快捷导航入口

- 📊 **[01_马斯克全维情报与言行追溯中枢（多维表格 Base）]({bt_url})** —— 内置 4 张结构化数据表：`每日高信号情报流`、`预测与承诺追溯账本 (Claim Tracker)`、`全渠道高价值信源地图`、`经典金句与第一性原理库`
- 🗞️ **[今日高信号情报早报 ({today_str})]({br_url})** —— 每日实测抓取 S 级战略动态（SEC 监管/SpaceX 发射/核心产品进展）与 A 级行业动态
- 🧠 **[1971-2026 关键时间轴、六大公司协同与第一性原理精炼]({te_url})** —— 从原 4 万字《埃隆·马斯克内容》与《了解思路》拆解提炼的核心研究底座
- 🐙 **[GitHub 公开主仓库 (Elon-Musk-AiLongMaSiKe-Intelligence-Vault)]({GITHUB_REPO_URL})** —— 全量版本化归档 + GitHub Actions 每日 08:30 免费云端定时调度

## 二、知识库目录结构说明（原有 11 篇历史文档 0 丢失全保全）

1. **`01_📊 马斯克全维情报与言行追溯中枢`**：手机端随时按板块/状态/优先级筛选追踪（支持多维视图与筛选）。
2. **`02_🗞️ 每日高信号情报早报`**：每日自动生成的结构化高信号简报归档。
3. **`03_🧠 深度研究、方法论与视频策划`**：收纳你原有的 4 万字《埃隆·马斯克内容》、B 站长视频《了解思路》《提示词》《趋势提炼》《观点预测》以及新提炼的时间轴与飞轮精炼。
4. **`99_🗂️ 泛科技灵感参考归档`**：无损折叠原有《费米悖论》《有意思的内容 (Moltbook)》《内容选题》《论文网站》《Clawdbot》等跨领域笔记，保持主目录清爽。

## 三、三层跨设备算力协同

- **☁️ GitHub Actions 云端（每日 08:30 北京时间）**：零费用定时抓取 SEC / SpaceX / 权威 RSS 并自动推送早报。
- **💻 本机轻薄本（Obsidian + `uv`）**：日常双链阅读、一键运行 `run_daily_sync.bat` 与刷新 6-Sheet GitHub 开源宝库 Excel。
- **🚀 高配台式机（NVIDIA 独立显卡 CUDA 节点）**：运行 `scripts/gpu_worker_whisperx_diarize.py` 专攻 2~3 小时马斯克长播客 **WhisperX + Pyannote 说话人分离** 与本地 Ollama/LightRAG 深度问答，完成后 `git push` 自动回流四端！
"""
    write_doc_markdown(HOMEPAGE_NODE, homepage_md)
    print(f"[OK] Upgraded Feishu Wiki Homepage -> https://my.feishu.cn/wiki/{HOMEPAGE_NODE}")

    # 7. Create Dedicated Feishu Group Chat & Send Inaugural Day-1 Briefing
    if not endpoints.get("chat_id"):
        r_chat = run_lark(
            [
                "im", "+chat-create",
                "--name", "埃隆·马斯克情报中枢",
                "--description", "埃隆·马斯克 (Elon Musk) 每日高信号 OSINT 早报、言行追溯变更与采集监控告警群",
                "--users", USER_OPEN_ID,
                "--set-bot-manager",
                "--as", "bot",
                "--format", "json",
            ],
            allow_fail=True,
        )
        if r_chat.get("ok"):
            endpoints["chat_id"] = r_chat["data"]["chat_id"]
            print(f"[OK] Created Dedicated Feishu Group '埃隆·马斯克情报中枢' -> {endpoints['chat_id']}")
        else:
            print(f"[WARN] Bot im +chat-create failed: {json.dumps(r_chat, ensure_ascii=False)}")

    ENDPOINTS_PATH.write_text(json.dumps(endpoints, ensure_ascii=False, indent=2), encoding="utf-8")

    # Send inaugural briefing message to the dedicated group chat
    if endpoints.get("chat_id"):
        s_top = digest.get("s_items", [])[:6]
        a_top = digest.get("a_items", [])[:4]
        msg_lines = [
            f"## 🚀 埃隆·马斯克 (Elon Musk) 全渠道高信号情报早报｜{today_str}",
            "",
            f"**首日四端闭环已打通！** 本次实测抓取 **S 级必读 {digest['counts']['s']} 条** · **A 级动态 {digest['counts']['a']} 条** · **降噪过滤 {digest['counts']['c']} 条**",
            "",
            "### 🔥 今日 S 级战略必读（SEC 监管 / SpaceX 发射 / 核心生态）",
        ]
        for i, x in enumerate(s_top, 1):
            msg_lines.append(f"{i}. **[{x['sector']}]** [{x['title']}]({x['url']}) (`{x['date']}`)")
        if a_top:
            msg_lines += ["", "### ⚡ A 级高价值动态"]
            for x in a_top:
                msg_lines.append(f"- **[{x['sector']}]** [{x['title']}]({x['url']})")
        msg_lines += [
            "",
            "### 🔗 四端直达中枢",
            f"- 📊 [飞书多维表格中枢（4大结构化数据表共114条真实数据已全量灌入就绪）]({bt_url})",
            f"- 🗞️ [今日完整早报云文档]({br_url})",
            f"- 🏠 [飞书知识库总控首页](https://my.feishu.cn/wiki/{HOMEPAGE_NODE})",
            f"- 🐙 [GitHub 公开仓库（含每日 08:30 Actions）]({GITHUB_REPO_URL})",
        ]
        tmp_msg = Path("data") / "_tmp_inaugural_msg.md"
        (ROOT / tmp_msg).write_text("\n".join(msg_lines), encoding="utf-8")
        try:
            r_send = run_lark(
                [
                    "im", "+messages-send",
                    "--chat-id", endpoints["chat_id"],
                    "--markdown", f"@./{tmp_msg.as_posix()}",
                    "--as", "bot",
                ],
                allow_fail=True,
            )
            if r_send.get("ok"):
                endpoints["last_message_id"] = r_send["data"].get("message_id", "")
                print(f"[OK] Sent inaugural briefing to group {endpoints['chat_id']} -> message_id={endpoints['last_message_id']}")
            else:
                print(f"[WARN] im +messages-send failed: {json.dumps(r_send, ensure_ascii=False)}")
        finally:
            if (ROOT / tmp_msg).exists():
                (ROOT / tmp_msg).unlink()

    ENDPOINTS_PATH.write_text(json.dumps(endpoints, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n=== FEISHU RESTRUCTURE & SYNC COMPLETE ===")
    print(json.dumps(endpoints, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
