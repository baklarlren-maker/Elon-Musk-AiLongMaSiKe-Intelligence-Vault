# -*- coding: utf-8 -*-
"""
飞书三端 V2 彻底清洗与出版级重灌脚本 (feishu_v2_clean_and_publish.py)：
1. 清空飞书多维表格「每日高信号情报流」(tbln5Tex5hhJc8tT) 中 V1 遗留的 34 条含裸 API 链接/未解码 SEC 单号的脏记录；
2. 增补新总纲要求的「必读星级」(⭐⭐⭐⭐⭐/⭐⭐⭐⭐/⭐⭐⭐) 与「处理状态」字段；
3. 重灌 6 条经实测解码与多源聚类后的高可读真事件（100% 人类可读链接，0 裸 API URL）；
4. 更新「预测与承诺追溯账本」(tblTT7rU2UQlitfD) 的 CLM-009（星舰双回收里程碑）与新增 CLM-019；
5. 按附件 2 飞书降级规范（零 Mermaid、零外链徽章）重写知识库总控首页、创刊第 001 期早报页，并新增「阅读路线图 & 殿堂必读 Top 30」节点；
6. 向「埃隆·马斯克情报中枢」群发送全新改版、3 分钟在群内即可读透的创刊第 001 期直读内参！
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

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


def run_lark(args: list[str], allow_fail: bool = False) -> dict:
    proc = subprocess.run(
        ["node", str(NODE_RUN_JS), *args],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=90,
    )
    out = proc.stdout.strip()
    data = json.loads(out) if out.startswith("{") else {"ok": False, "stdout": out[:300], "stderr": proc.stderr[:300]}
    is_ok = data.get("ok") is True or ("manifest_version" in data and proc.returncode == 0)
    if not is_ok and not allow_fail:
        print(f"[ERROR] lark-cli failed for {args[:4]}: {data}")
        sys.exit(1)
    return data


def list_records_via_ndjson(base_token: str, table_id: str) -> list[dict]:
    res = run_lark([
        "base", "+record-list",
        "--base-token", base_token,
        "--table-id", table_id,
        "--limit", "100",
        "--as", "user",
    ])
    records: list[dict] = []
    rec_file = Path(res["record_file"]) if res.get("record_file") else None
    man_file = Path(res["manifest_file"]) if res.get("manifest_file") else None
    if rec_file and rec_file.exists():
        for line in rec_file.read_text(encoding="utf-8").splitlines():
            if line.strip():
                records.append(json.loads(line))
        rec_file.unlink(missing_ok=True)
    if man_file and man_file.exists():
        man_file.unlink(missing_ok=True)
    return records


def strip_frontmatter(md_text: str) -> str:
    if md_text.startswith("---"):
        parts = re.split(r"^---\s*$", md_text, maxsplit=2, flags=re.M)
        if len(parts) >= 3:
            return parts[2].strip()
    return md_text.strip()


def update_doc_md(node_token: str, md_content: str, label: str) -> None:
    tmp = Path("data") / "_tmp_feishu_v2_doc.md"
    (ROOT / tmp).write_text(md_content, encoding="utf-8")
    try:
        run_lark([
            "docs", "+update",
            "--doc", node_token,
            "--command", "overwrite",
            "--doc-format", "markdown",
            "--content", f"@./{tmp.as_posix()}",
            "--as", "user",
        ])
        print(f"[OK] Updated Feishu Wiki doc ({label}) -> {node_token}")
    finally:
        (ROOT / tmp).unlink(missing_ok=True)


def main() -> None:
    # Clean any leftover temp ndjson/manifest files in ROOT from prior run
    for old_tmp in list(ROOT.glob("tbl*.ndjson")) + list(ROOT.glob("tbl*.manifest.json")):
        old_tmp.unlink(missing_ok=True)

    ep = json.loads(ENDPOINTS_PATH.read_text(encoding="utf-8"))
    base_token = ep["base_token"]
    tbl_daily = ep["table_ids"]["daily_intel"]
    tbl_claims = ep["table_ids"]["claim_tracker"]

    # 1. Purge all old v1 dirty records from daily_intel table in one batch delete call
    print("[STEP 1/5] Purging dirty V1 records from Feishu Bitable daily_intel...")
    old_records = list_records_via_ndjson(base_token, tbl_daily)
    old_ids = [r["record_id"] for r in old_records if r.get("record_id")]
    if old_ids:
        del_cmd = ["base", "+record-delete", "--base-token", base_token, "--table-id", tbl_daily]
        for rid in old_ids:
            del_cmd.extend(["--record-id", rid])
        del_cmd.extend(["--yes", "--as", "user"])
        run_lark(del_cmd)
    print(f"[OK] Purged {len(old_ids)} dirty V1 records from daily_intel ({tbl_daily})")

    # 2. Ensure new fields: 必读星级 & 处理状态
    print("[STEP 2/5] Ensuring '必读星级' and '处理状态' fields exist...")
    f_list = run_lark([
        "base", "+field-list",
        "--base-token", base_token,
        "--table-id", tbl_daily,
        "--as", "user",
    ])
    existing_fields = {f.get("field_name") or f.get("name") for f in (f_list.get("data", {}).get("fields", []) or f_list.get("data", {}).get("items", []))}
    to_create = []
    if "必读星级" not in existing_fields:
        to_create.append({
            "name": "必读星级",
            "type": "select",
            "multiple": False,
            "options": [
                {"name": "⭐⭐⭐⭐⭐ 必读基石"},
                {"name": "⭐⭐⭐⭐ 强推精读"},
                {"name": "⭐⭐⭐ 选读参考"},
            ],
        })
    if "处理状态" not in existing_fields:
        to_create.append({
            "name": "处理状态",
            "type": "select",
            "multiple": False,
            "options": [
                {"name": "已核验直读"},
                {"name": "已回填百科"},
                {"name": "待持续追踪"},
            ],
        })
    if to_create:
        tmp_f = Path("data") / "_tmp_new_fields.json"
        (ROOT / tmp_f).write_text(json.dumps(to_create, ensure_ascii=False), encoding="utf-8")
        try:
            run_lark([
                "base", "+field-create",
                "--base-token", base_token,
                "--table-id", tbl_daily,
                "--json", f"@./{tmp_f.as_posix()}",
                "--as", "user",
            ])
            print(f"[OK] Created fields: {[x['name'] for x in to_create]}")
        finally:
            (ROOT / tmp_f).unlink(missing_ok=True)

    # 3. Populate 6 curated, decoded, 100% human-readable true events
    curated_events = [
        {
            "标题": "【史上首次】SpaceX 星舰第 16 飞实现“助推器+飞船”两级全箭双回收 (Double Catch)",
            "日期": "2026-12-22",
            "信号等级": ["S级-战略必读"],
            "所属板块": ["SpaceX"],
            "必读星级": ["⭐⭐⭐⭐⭐ 必读基石"],
            "处理状态": ["已回填百科"],
            "核心提炼摘要": "Starship Flight 16（V3第5飞，载荷Starlink Group 31-3）在德州星舰基地史上首次同任务完成一级超重助推器与二级星舰飞船双双完整捕获回收。马斯克确认飞船“状态良好，将重复使用”，直指多行星生存根本；直接推动承诺 CLM-009 达成最关键历史里程碑。",
            "信源渠道": "SpaceX 官方任务页 / 路透 / 纽约时报 / 新华网 / 澎湃等 10 源聚类",
            "原文链接": "https://www.spacex.com/launches/starship-flight-16",
        },
        {
            "标题": "【SEC Form 4 实锤】马斯克向 Invest America / Trump Accounts 慈善赠与 1,000 万股 SpaceX 股票",
            "日期": "2026-12-21",
            "信号等级": ["S级-战略必读"],
            "所属板块": ["SpaceX"],
            "必读星级": ["⭐⭐⭐⭐⭐ 必读基石"],
            "处理状态": ["已回填百科"],
            "核心提炼摘要": "实测解析 SEC XML 原件（0001104659-26-139807）：马斯克于 12 月 18 日向 Trump Accounts 慈善赠与 10,000,000 股 SpaceX (SPCX) Class A 普通股（代码 G，$0），余下持有 832,091,670 股 Class A；与全美 920 万儿童账户获股报道双向实锤。",
            "信源渠道": "SEC EDGAR XML 实测解码 + 财联社交叉印证",
            "原文链接": "https://www.sec.gov/Archives/edgar/data/1494730/000110465926139807/xslF345X06/tm2632362-1_4seq1.xml",
        },
        {
            "标题": "【SEC 8-K 法律披露】特斯拉与 SpaceX 合并谈判因估值未达一致正式中止",
            "日期": "2026-12-07",
            "信号等级": ["S级-战略必读"],
            "所属板块": ["Tesla"],
            "必读星级": ["⭐⭐⭐⭐⭐ 必读基石"],
            "处理状态": ["已回填百科"],
            "核心提炼摘要": "实测解析 Tesla 8-K (Item 8.01)：双方特别委员会就潜在业务合并未能就估值等条款达成一致，正式终止谈判并解散特斯拉特别委员会。结合 SpaceX 已于 2026-02 全资收购 xAI，马斯克帝国当前确立“SpaceX+xAI 一体化”与“Tesla 独立上市实体”双核并行格局。",
            "信源渠道": "SEC EDGAR (Tesla Form 8-K 原件解码)",
            "原文链接": "https://www.sec.gov/Archives/edgar/data/1318605/000162828026077532/tsla-20261207.htm",
        },
        {
            "标题": "【SEC 架构实锤】SpaceX 已于 2026-02 全资收购 xAI 并于 2026-05 完成 1 拆 5 拆股",
            "日期": "2026-06-17",
            "信号等级": ["S级-战略必读"],
            "所属板块": ["xAI"],
            "必读星级": ["⭐⭐⭐⭐⭐ 必读基石"],
            "处理状态": ["已回填百科"],
            "核心提炼摘要": "实测解析马斯克 SEC Form 4 (0001628280-26-044069) 脚注 [F1][F2]：SpaceX (SPCX) 于 2026-02-02 正式收购 X.AI Holdings Corp. (xAI) 使其成为全资子公司，并于 2026-05-04 实施 1 拆 5 拆股；同步在 TSLA Form 4 完成 3.04 亿股期权行权。",
            "信源渠道": "SEC EDGAR XML 实测解码（关键架构基石）",
            "原文链接": "https://www.sec.gov/Archives/edgar/data/1494730/000162828026044069/xslF345X06/wk-form4_1781740812.xml",
        },
        {
            "标题": "【Tesla 产品争议】Cybercab $29,990 首单私人协议严禁商用网约车 + Autopilot 致死新诉讼",
            "日期": "2026-12-21",
            "信号等级": ["A级-高价值动态"],
            "所属板块": ["Tesla"],
            "必读星级": ["⭐⭐⭐⭐ 强推精读"],
            "处理状态": ["待持续追踪"],
            "核心提炼摘要": "Electrek 曝光特斯拉首辆私人购买 Cybercab 合同限制买方仅能个人非商用（禁跑网约车），与长期描绘的“私家车加入 Robotaxi 网络躺赚”形成阶段落差；同日因一起 Autopilot 横穿半挂车致医生死亡案遭起诉。",
            "信源渠道": "Electrek 一手报道",
            "原文链接": "https://electrek.co/2026/12/21/tesla-first-cybercab-buyer-commercial-use-ban/",
        },
        {
            "标题": "【SpaceX 国防星盾】美太空军机密任务 USSF-494 定档 12 月 28 日部署 Starshield 骨干卫星",
            "日期": "2026-12-28",
            "信号等级": ["A级-高价值动态"],
            "所属板块": ["SpaceX"],
            "必读星级": ["⭐⭐⭐⭐ 强推精读"],
            "处理状态": ["已核验直读"],
            "核心提炼摘要": "猎鹰 9 号确认于 UTC 2026-12-28 01:48 从范登堡 SLC-4E 发射 USSF-494 任务，为美国太空军 SDN Backbone 太空数据网络骨干部署 Starshield 军工低轨卫星，凸显 SpaceX 高毛利国防级业务护城河。",
            "信源渠道": "SpaceX 官方任务页（常规星链批次已沉降 raw/）",
            "原文链接": "https://www.spacex.com/launches/ussf494",
        },
    ]

    tmp_rec = Path("data") / "_tmp_v2_curated_recs.json"
    (ROOT / tmp_rec).write_text(json.dumps({"create_records": curated_events}, ensure_ascii=False), encoding="utf-8")
    try:
        run_lark([
            "base", "+record-batch-create",
            "--base-token", base_token,
            "--table-id", tbl_daily,
            "--json", f"@./{tmp_rec.as_posix()}",
            "--as", "user",
        ])
        print(f"[OK] Populated {len(curated_events)} curated V2 events into daily_intel (0 raw API URLs!)")
    finally:
        (ROOT / tmp_rec).unlink(missing_ok=True)

    # 3b. Update CLM-009 & add CLM-019 in Claim Tracker table
    print("[STEP 3/5] Syncing CLM-009 & CLM-019 to Feishu Claim Tracker table...")
    clm_rows = list_records_via_ndjson(base_token, tbl_claims)
    has_clm19 = False
    for row in clm_rows:
        rid = row.get("record_id")
        name_val = str(row.get("承诺事项", ""))
        if "CLM-009" in name_val and rid:
            upd = {
                "当前状态": ["已兑现"],
                "实际进展与出处": "2024-10五飞筷子夹助推器；2025-05九飞复飞二手助推器；2026-12-21/22第16飞(Starship V3)史上首次完成“助推器+飞船”两级全箭双回收，马斯克称状态良好将重复使用（SpaceX官方任务页+10源核验）。",
            }
            tmp_u = Path("data") / "_tmp_clm009.json"
            (ROOT / tmp_u).write_text(json.dumps(upd, ensure_ascii=False), encoding="utf-8")
            try:
                run_lark([
                    "base", "+record-upsert",
                    "--base-token", base_token,
                    "--table-id", tbl_claims,
                    "--record-id", rid,
                    "--json", f"@./{tmp_u.as_posix()}",
                    "--as", "user",
                ])
                print(f"[OK] Updated CLM-009 in Claim Tracker ({rid})")
            finally:
                (ROOT / tmp_u).unlink(missing_ok=True)
        if "CLM-019" in name_val:
            has_clm19 = True

    if not has_clm19:
        new_c19 = {
            "create_records": [{
                "承诺事项": "CLM-019 SpaceX全资收购xAI与Tesla合并谈判分界",
                "提出时间": "2026-02-02",
                "所属领域": ["商业与资本"],
                "原话承诺内容": "整合SpaceX与xAI构建太空算力与AI协同，同时由Tesla特别委员会评估与SpaceX潜在合并。",
                "目标兑现期": "2026",
                "当前状态": ["已调整"],
                "实际进展与出处": "SEC Form 4实锤SpaceX于2026-02-02完成全资收购xAI并于2026-05-04实施1拆5拆股；Tesla于2026-12-07递交8-K宣告因估值未达一致终止与SpaceX合并谈判。",
            }]
        }
        tmp_c19 = Path("data") / "_tmp_c19.json"
        (ROOT / tmp_c19).write_text(json.dumps(new_c19, ensure_ascii=False), encoding="utf-8")
        try:
            run_lark([
                "base", "+record-batch-create",
                "--base-token", base_token,
                "--table-id", tbl_claims,
                "--json", f"@./{tmp_c19.as_posix()}",
                "--as", "user",
            ])
            print("[OK] Added CLM-019 to Claim Tracker")
        finally:
            (ROOT / tmp_c19).unlink(missing_ok=True)

    # 4. Overwrite Feishu Wiki Homepage (degraded version), Issue #001, and create Roadmap Wiki node
    print("[STEP 4/5] Rewriting Feishu Wiki Homepage, Weekly Issue #001, and creating Reading Roadmap node...")
    home_md = (ROOT / "feishu_export" / "00_马斯克情报库总览_飞书降级版.md").read_text(encoding="utf-8")
    update_doc_md(ep["homepage_node"], home_md, "Wiki Homepage (Degraded V2)")

    issue1_md = strip_frontmatter((ROOT / "weekly" / "issue-001.md").read_text(encoding="utf-8"))
    update_doc_md(ep["brief_doc_2026-12-23"], issue1_md, "Weekly Issue #001 (2026-12-23)")

    roadmap_node = ep.get("roadmap_doc")
    if not roadmap_node:
        r_rm = run_lark([
            "wiki", "+node-create",
            "--parent-node-token", ep["research_parent_token"],
            "--obj-type", "docx",
            "--title", "⭐ 马斯克从入门到精通阅读路线图 & 殿堂必读 Top 30",
            "--as", "user",
        ])
        roadmap_node = r_rm["data"]["node_token"]
        ep["roadmap_doc"] = roadmap_node
        ENDPOINTS_PATH.write_text(json.dumps(ep, ensure_ascii=False, indent=2), encoding="utf-8")
    rm_md = (
        strip_frontmatter((ROOT / "wiki" / "roadmap" / "01_马斯克从入门到精通阅读路线图.md").read_text(encoding="utf-8"))
        + "\n\n---\n\n"
        + strip_frontmatter((ROOT / "wiki" / "roadmap" / "02_马斯克殿堂级必读经典Top30.md").read_text(encoding="utf-8"))
    )
    update_doc_md(roadmap_node, rm_md, "Reading Roadmap & Top 30 Seminal Archive")

    # 5. Send brand-new 3-minute self-contained executive digest to Feishu group
    print("[STEP 5/5] Sending V2 3-minute self-contained executive briefing to Feishu Group...")
    group_msg = (
        "🚀 【马斯克观察周刊 · 创刊第 001 期（V2 出版级改版）】2026-12-23\n"
        "已彻底清理旧版 34 条杂乱原始记录与裸 API 链接！今后本群只推「点开即读透」的真事件，常规噪音与原始 XML/JSON 全部沉降底层 raw/。\n\n"
        "━━━ 🏆 本期封面焦点（⭐⭐⭐⭐⭐ 必读基石）━━━\n"
        "1️⃣ 【SpaceX 星舰第 16 飞：人类首次全箭双回收】\n"
        "• 发生了什么：12 月 21-22 日 Starship Flight 16（V3 第 5 飞，部署 Starlink Group 31-3）在德州星舰基地史上首次同任务完成「一级超重助推器 + 二级星舰飞船」完整捕获回收（Double Catch）。\n"
        "• 马斯克原话：“状态良好，将重复使用。” / “可重复使用是实现多行星生存的根本。”\n"
        "• 承诺账本联动：CLM-009（星舰完全可复用轨道火箭）正式攻克最核心历史里程碑，已同步回填 SpaceX 活体百科。\n"
        "• 官方可读页：https://www.spacex.com/launches/starship-flight-16\n\n"
        "━━━ 🏛️ SEC 真金白银原件解码（⭐⭐⭐⭐⭐）━━━\n"
        "2️⃣ 【12-21 SEC Form 4 实锤：马斯克赠与 1,000 万股 SpaceX 股票】\n"
        "• XML 实测解码：12 月 18 日向 Invest America / Trump Accounts（覆盖约 920 万儿童账户）慈善赠与 10,000,000 股 SpaceX (SPCX) Class A 股票（$0 对价），赠与后个人仍持 832,091,670 股 Class A。\n"
        "• SEC 官网页：https://www.sec.gov/Archives/edgar/data/1494730/000110465926139807/xslF345X06/tm2632362-1_4seq1.xml\n\n"
        "3️⃣ 【12-07 Tesla 8-K 法律实锤：与 SpaceX 合并谈判因估值中止】\n"
        "• 8-K 原件解码：双方特别委员会未能就潜在业务合并的估值等条款达成一致，正式终止谈判并解散特斯拉特别委员会。\n"
        "• 关键背景（6 月 SEC Form 4 实锤）：SpaceX 已于 2026-02-02 全资收购 xAI 并完成 1 拆 5 拆股，当前确立「SpaceX+xAI 一体化」与「Tesla 独立上市」双核格局。\n"
        "• SEC 官网页：https://www.sec.gov/Archives/edgar/data/1318605/000162828026077532/tsla-20261207.htm\n\n"
        "━━━ 🔥 其他高信号动态卡片（⭐⭐⭐⭐）━━━\n"
        "4️⃣ 【Tesla Cybercab 首单协议争议】Electrek 曝光首辆 $29,990 私人 Cybercab 合同禁止商业网约车运营，与“私家车加入 Robotaxi 躺赚”愿景存阶段落差：https://electrek.co/2026/12/21/tesla-first-cybercab-buyer-commercial-use-ban/\n"
        "5️⃣ 【SpaceX 国防星盾】美太空军机密任务 USSF-494 定档 UTC 12-28 01:48 发射 Starshield 骨干卫星：https://www.spacex.com/launches/ussf494\n\n"
        "━━━ 📌 三端一键直达 ━━━\n"
        "• 飞书星级多维表格（已清脏重灌）：https://my.feishu.cn/wiki/IqjuwgcsoihA6CkPYmOcIWn2ntm\n"
        "• 本期完整周刊（飞书知识库）：https://my.feishu.cn/wiki/GacjwaGlXiJUyjkwakIcUfYgnHy\n"
        f"• ⭐ 五阶必读路线图 & Top 30：https://my.feishu.cn/wiki/{roadmap_node}\n"
        "• GitHub 公开 SSOT 主库：https://github.com/baklarlren-maker/Elon-Musk-AiLongMaSiKe-Intelligence-Vault"
    )
    res_msg = run_lark([
        "im", "+messages-send",
        "--chat-id", ep["chat_id"],
        "--text", group_msg,
        "--as", "bot",
    ])
    ep["last_message_id_v2"] = res_msg.get("data", {}).get("message_id", "")
    ENDPOINTS_PATH.write_text(json.dumps(ep, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[DONE] Feishu V2 clean, upgrade, rewrite & group broadcast complete! msg_id={ep['last_message_id_v2']}")


if __name__ == "__main__":
    main()
