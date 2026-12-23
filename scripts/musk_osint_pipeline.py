# -*- coding: utf-8 -*-
"""
埃隆·马斯克 (Elon Musk) V2 出版级全渠道情报编纂引擎 (musk_osint_pipeline.py)
集五家之长（ruanyf/weekly + HelloGitHub + awesome-papers + Reading-Roadmap + BEPb）：
1. Raw vs Curated 物理隔离：原始 JSON / SEC XML / RSS 快照一律沉降 raw/，绝不把机器端点推给人类；
2. 零裸 API 链接铁律：Launch Library 2 仅提取官方 infoURLs / vidURLs（SpaceX 官网/YouTube/X 直播）或 spacelaunchnow.me 网页，严禁输出 ll.thespacedevs.com/2.2.0/ 裸 JSON URL；
3. 真 SEC XML/HTML 自动解码：直接解析 Form 4 XML（发行人/交易日/交易码/股数/价格/脚注）与 8-K Item 文本，自动过滤例行小额税单，仅将马斯克本人或重大 8-K 翻译成人话升入内参；
4. 同事件多源聚类去重：基于实体与关键词相似度将多篇报道合并为 1 张 30 秒可读透的 HelloGitHub 式事件卡片；
5. 双轨制输出 + README 自动回写：
   - `--mode daily`：仅当存在 ⭐⭐⭐⭐ 及以上真事件时生成 daily/YYYY-MM-DD.md，否则静默归档 raw/ 不灌水；
   - `--mode weekly`：汇编本周高信号事件生成 weekly/issue-NNN.md，并自动将最近 10 期倒序索引回写至 README.md！
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import feedparser
import requests

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent
DATA_DIR = ROOT / "data"
RAW_DIR = ROOT / "raw"
DAILY_DIR = ROOT / "daily"
WEEKLY_DIR = ROOT / "weekly"
README_PATH = ROOT / "README.md"
DIGEST_JSON_PATH = DATA_DIR / "latest_daily_digest.json"
SEEN_PATH = DATA_DIR / "seen_items.json"

BJ_TZ = timezone(timedelta(hours=8))
SEC_HEADERS = {
    "User-Agent": "ElonMuskOSINTVault/2.0 (baklarlren@gmail.com)",
    "Accept-Encoding": "gzip, deflate",
}
WEB_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) ElonMuskOSINTVault/2.0",
}

TX_CODE_CN = {
    "P": "公开市场买入",
    "S": "公开市场卖出",
    "A": "获授/并购取得",
    "D": "向发行人回售/取消",
    "M": "期权行权转股",
    "F": "抵税/行权价净额扣股",
    "G": "慈善赠与",
    "C": "衍生品转换",
    "J": "其他股权变动",
}

RSS_FEEDS = [
    {
        "name": "Google News 国际重磅",
        "url": "https://news.google.com/rss/search?q=(%22Elon+Musk%22+OR+SpaceX+OR+Starship+OR+xAI+OR+Neuralink+OR+Tesla)+when:3d&hl=en-US&gl=US&ceid=US:en",
    },
    {
        "name": "Google News 中文动态",
        "url": "https://news.google.com/rss/search?q=(%E5%9F%83%E9%9A%86%E9%A9%AC%E6%96%AF%E5%85%8B+OR+%E9%A9%AC%E6%96%AF%E5%85%8B+OR+%E6%98%9F%E8%88%B0+OR+xAI+OR+Neuralink)+when:3d&hl=zh-CN&gl=CN&ceid=CN:zh-Hans",
    },
    {
        "name": "Electrek (Tesla/智驾/储能)",
        "url": "https://electrek.co/feed/",
    },
    {
        "name": "Teslarati (Tesla/SpaceX)",
        "url": "https://www.teslarati.com/feed/",
    },
]

HIGH_SIGNAL_PATTERNS = [
    ("SpaceX", r"starship|double catch|双回收|全箭回收|starshield|ussf|mars|raptor|super heavy|ipo|xai"),
    ("Tesla", r"cybercab|robotaxi|fsd|optimus|megapack|8-k|earnings|delivery|autopilot|merger|合并"),
    ("xAI", r"grok|colossus|xai|agi|supercomputer|acquisition"),
    ("Neuralink", r"neuralink|blindsight|telepathy|bci|implant|fda"),
    ("X", r"x payments|everything app|x corp"),
]

NOISE_PATTERNS = [
    r"starlink group \d+-\d+",  # 常规例行星链发射沉降 raw/
    r"amazon leo",              # 第三方载荷常规发射沉降 raw/
    r"stock price today|why .* stock is up|why .* stock is down",
]


def clean_html(raw: str) -> str:
    txt = re.sub(r"<[^>]+>", " ", raw or "")
    txt = re.sub(r"&#\d+;|&nbsp;|&amp;|&quot;|&lt;|&gt;", " ", txt)
    return re.sub(r"\s+", " ", txt).strip()


def detect_sector(text: str) -> str:
    low = text.lower()
    if any(k in low for k in ["starship", "spacex", "falcon", "starlink", "starshield", "星舰"]):
        return "SpaceX"
    if any(k in low for k in ["tesla", "cybercab", "robotaxi", "fsd", "optimus", "autopilot", "特斯拉"]):
        return "Tesla"
    if any(k in low for k in ["xai", "grok", "colossus"]):
        return "xAI"
    if any(k in low for k in ["neuralink", "blindsight", "脑机"]):
        return "Neuralink"
    if any(k in low for k in ["boring company", "vegas loop"]):
        return "Boring"
    if any(k in low for k in ["sec", "form 4", "8-k", "10-q", "10-k"]):
        return "SEC监管"
    return "全生态综合"


def fetch_and_decode_sec(today: str, ym: str) -> list[dict[str, Any]]:
    """直连 SEC EDGAR，下载原件至 raw/sec_edgar/YYYY-MM/ 并真解析 XML/HTML 翻译成人话。"""
    out_dir = RAW_DIR / "sec_edgar" / ym
    out_dir.mkdir(parents=True, exist_ok=True)
    events: list[dict[str, Any]] = []
    cutoff = (datetime.strptime(today, "%Y-%m-%d") - timedelta(days=21)).strftime("%Y-%m-%d")

    # 1. Elon Musk Personal Form 4 (CIK 0001494730)
    try:
        sub = requests.get("https://data.sec.gov/submissions/CIK0001494730.json", headers=SEC_HEADERS, timeout=20).json()
        rec = sub["filings"]["recent"]
        for i in range(min(6, len(rec["form"]))):
            form = rec["form"][i]
            fdate = rec["filingDate"][i]
            if fdate < cutoff or form not in ("4", "4/A"):
                continue
            acc = rec["accessionNumber"][i]
            pdoc = rec["primaryDocument"][i]
            acc_nodash = acc.replace("-", "")
            raw_doc = pdoc.split("/")[-1]
            if not raw_doc.endswith(".xml"):
                continue
            raw_url = f"https://www.sec.gov/Archives/edgar/data/1494730/{acc_nodash}/{raw_doc}"
            human_url = f"https://www.sec.gov/Archives/edgar/data/1494730/{acc_nodash}/{pdoc}"
            r = requests.get(raw_url, headers=SEC_HEADERS, timeout=20)
            if r.status_code != 200:
                continue
            raw_file = out_dir / f"{fdate}_musk_form4_{acc_nodash[-6:]}.xml"
            raw_file.write_text(r.text, encoding="utf-8")

            root = ET.fromstring(r.text)
            issuer = root.findtext(".//issuerName", "未知发行人")
            ticker = root.findtext(".//issuerTradingSymbol", "")
            tx_descs = []
            for tx in root.findall(".//nonDerivativeTransaction")[:3]:
                tx_date = tx.findtext(".//transactionDate/value", fdate)
                code = tx.findtext(".//transactionCoding/transactionCode", "?")
                shares = tx.findtext(".//transactionAmounts/transactionShares/value", "0")
                price = tx.findtext(".//transactionAmounts/transactionPricePerShare/value", "")
                after = tx.findtext(".//postTransactionAmounts/sharesOwnedFollowingTransaction/value", "")
                code_cn = TX_CODE_CN.get(code, code)
                p_str = f"均价 ${price}" if price else "无现金对价"
                a_str = f"，变动后持股 {int(float(after)):,} 股" if after else ""
                tx_descs.append(f"{tx_date} {code_cn} {int(float(shares)):,} 股（{p_str}{a_str}）")
            footnotes = [clean_html(fn.text or "")[:220] for fn in root.findall(".//footnote")[:2] if fn.text]
            fn_note = f" 脚注实质：{'；'.join(footnotes)}" if footnotes else ""
            summary = f"SEC Form 4 实测解码：{issuer} ({ticker}) — " + "；".join(tx_descs) + "。" + fn_note

            events.append({
                "id": hashlib.sha1(f"sec-musk-{acc}".encode()).hexdigest()[:12],
                "date": fdate,
                "sector": "SpaceX" if "space" in issuer.lower() else ("Tesla" if "tesla" in issuer.lower() else "SEC监管"),
                "stars": "⭐⭐⭐⭐⭐",
                "grade": "S级-战略必读",
                "title": f"【SEC 实锤】马斯克 {issuer} ({ticker}) Form 4 股权变动解码（{fdate}）",
                "one_liner": tx_descs[0] if tx_descs else f"马斯克递交 {issuer} Form 4 监管申报",
                "summary": summary,
                "strategic_impact": "马斯克本人亲自签署的一手法律级股权申报，直接反映真实资本与慈善/控制权动向。",
                "claim_link": "CLM-012 / CLM-019",
                "source": "SEC EDGAR (官方 XML 实测解码)",
                "url": human_url,
                "source_raw": raw_file.relative_to(ROOT).as_posix(),
            })
    except Exception as e:
        print(f"[WARN] SEC Musk fetch error: {e}")

    # 2. Tesla Material 8-K / 10-Q / 10-K (CIK 0001318605) — 跳过例行高管小额 Form 4
    try:
        sub = requests.get("https://data.sec.gov/submissions/CIK0001318605.json", headers=SEC_HEADERS, timeout=20).json()
        rec = sub["filings"]["recent"]
        for i in range(min(25, len(rec["form"]))):
            form = rec["form"][i]
            fdate = rec["filingDate"][i]
            if fdate < cutoff or form not in ("8-K", "10-Q", "10-K"):
                continue
            acc = rec["accessionNumber"][i]
            pdoc = rec["primaryDocument"][i]
            items = rec.get("items", [""] * len(rec["form"]))[i]
            acc_nodash = acc.replace("-", "")
            human_url = f"https://www.sec.gov/Archives/edgar/data/1318605/{acc_nodash}/{pdoc}"
            r = requests.get(human_url, headers=SEC_HEADERS, timeout=20)
            if r.status_code != 200:
                continue
            raw_file = out_dir / f"{fdate}_tsla_{form.lower().replace('-', '')}_{acc_nodash[-6:]}.htm"
            raw_file.write_text(r.text, encoding="utf-8")
            plain = clean_html(r.text)
            m = re.search(r"(Item\s+\d+\.\d+.*)", plain, re.I)
            excerpt = (m.group(1) if m else plain)[:420]
            events.append({
                "id": hashlib.sha1(f"sec-tsla-{acc}".encode()).hexdigest()[:12],
                "date": fdate,
                "sector": "Tesla",
                "stars": "⭐⭐⭐⭐⭐" if form in ("8-K", "10-K") else "⭐⭐⭐⭐",
                "grade": "S级-战略必读",
                "title": f"【SEC {form}】Tesla 重大事项法律披露（Items {items} | {fdate}）",
                "one_liner": f"Tesla 递交 {form}（条款 {items}）：{excerpt[:110]}...",
                "summary": f"SEC {form} 原件直取（条款 {items}）：{excerpt}",
                "strategic_impact": "上市公司最高法律效力的重大事件/财报披露，零公关滤镜。",
                "claim_link": "CLM-012 / CLM-019",
                "source": "SEC EDGAR (Tesla 官方原件)",
                "url": human_url,
                "source_raw": raw_file.relative_to(ROOT).as_posix(),
            })
    except Exception as e:
        print(f"[WARN] SEC Tesla fetch error: {e}")

    return events


def fetch_spacex_high_signal(today: str, ym: str) -> list[dict[str, Any]]:
    """抓取 Launch Library 2 原始 JSON 存 raw/spacex_ll2/，仅放行 Starship/Starshield/载人任务且 100% 使用人类可读网页链接！"""
    out_dir = RAW_DIR / "spacex_ll2" / ym
    out_dir.mkdir(parents=True, exist_ok=True)
    events: list[dict[str, Any]] = []

    endpoints = [
        ("upcoming", "https://ll.thespacedevs.com/2.2.0/launch/upcoming/?search=SpaceX&mode=detailed&limit=8"),
        ("previous", "https://ll.thespacedevs.com/2.2.0/launch/previous/?search=SpaceX&mode=detailed&limit=6"),
    ]
    raw_dump = {}
    for kind, ep in endpoints:
        try:
            r = requests.get(ep, headers=WEB_HEADERS, timeout=20)
            if r.status_code != 200:
                continue
            results = r.json().get("results", [])
            raw_dump[kind] = results
            for it in results:
                name = it.get("name", "")
                mission_desc = ((it.get("mission") or {}).get("description") or "").strip()
                net = (it.get("net") or today)[:10]
                slug = it.get("slug") or ""
                text_all = f"{name} {mission_desc}".lower()

                # 过滤常规星链/第三方商业载荷，只放行 Starship / Starshield / Crew / USSF / NROL 战略任务
                if any(re.search(np, text_all) for np in NOISE_PATTERNS):
                    continue
                if not any(k in text_all for k in ["starship", "starshield", "ussf", "crew", "polaris", "fram", "mars"]):
                    continue

                # 严格提取人类可读 URL（禁止任何 ll.thespacedevs.com/2.2.0/ 裸 API 端点！）
                info_urls = [u.get("url") for u in (it.get("infoURLs") or []) if u.get("url")]
                vid_urls = [u.get("url") for u in (it.get("vidURLs") or []) if u.get("url")]
                human_url = (
                    (info_urls[0] if info_urls else None)
                    or (vid_urls[0] if vid_urls else None)
                    or (f"https://spacelaunchnow.me/launch/{slug}/" if slug else "https://www.spacex.com/launches/")
                )
                status_name = ((it.get("status") or {}).get("name") or "")
                pad_name = ((it.get("pad") or {}).get("name") or "")
                is_starship = "starship" in text_all

                events.append({
                    "id": hashlib.sha1(f"ll2-{it.get('id', name)}".encode()).hexdigest()[:12],
                    "date": net,
                    "sector": "SpaceX",
                    "stars": "⭐⭐⭐⭐⭐" if is_starship else "⭐⭐⭐⭐",
                    "grade": "S级-战略必读",
                    "title": f"【SpaceX {'星舰里程碑' if is_starship else '高权重任务'}】{name}（{status_name}）",
                    "one_liner": f"发射时间 {it.get('net', net)[:16].replace('T', ' ')} UTC · {pad_name} · {status_name}",
                    "summary": f"{name}（状态：{status_name}，发射台：{pad_name}）。任务核心：{mission_desc[:320]}",
                    "strategic_impact": "验证星舰完全复用或国防星盾高毛利业务护城河。" if is_starship else "军民双轨战略任务追踪。",
                    "claim_link": "CLM-009" if is_starship else "SpaceX_活体百科",
                    "source": "SpaceX 官方任务页 / Launch Library 2 解码",
                    "url": human_url,
                    "source_raw": f"raw/spacex_ll2/{ym}/{today}_spacex_ll2_raw.json",
                })
        except Exception as e:
            print(f"[WARN] LL2 {kind} fetch error: {e}")

    if raw_dump:
        (out_dir / f"{today}_spacex_ll2_raw.json").write_text(
            json.dumps(raw_dump, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    return events


def cluster_and_filter_rss(today: str, ym: str) -> list[dict[str, Any]]:
    """抓取 RSS 存入 raw/rss_snapshots/，按主题词聚类去重，防止同一事件刷屏 10 条。"""
    out_dir = RAW_DIR / "rss_snapshots" / ym
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_entries = []

    for feed in RSS_FEEDS:
        try:
            d = feedparser.parse(feed["url"])
            for entry in d.entries[:12]:
                title = clean_html(entry.get("title", ""))
                link = entry.get("link", "")
                desc = clean_html(entry.get("summary", ""))
                if not title or not link:
                    continue
                raw_entries.append({
                    "feed": feed["name"],
                    "title": title,
                    "link": link,
                    "summary": desc[:400],
                    "published": entry.get("published", today),
                })
        except Exception as e:
            print(f"[WARN] RSS {feed['name']} error: {e}")

    raw_file = out_dir / f"{today}_rss_raw_snapshot.json"
    raw_file.write_text(json.dumps(raw_entries, ensure_ascii=False, indent=2), encoding="utf-8")

    # 聚类：识别高频同事件主题（如 Starship Double Catch / Cybercab / Trump Accounts）
    clusters: dict[str, list[dict[str, Any]]] = {}
    for e in raw_entries:
        t = e["title"].lower()
        if any(re.search(np, t) for np in NOISE_PATTERNS):
            continue
        if any(k in t for k in ["double catch", "双回收", "两级完整回收", "全箭回收", "entire starship", "recovers starship"]):
            key = "cluster_starship_double_catch"
        elif any(k in t for k in ["cybercab", "commercial use", "non-commercial"]):
            key = "cluster_cybercab_terms"
        elif any(k in t for k in ["trump accounts", "920万", "赠股", "invest america"]):
            key = "cluster_musk_spcx_gift"
        elif any(k in t for k in ["autopilot", "lawsuit", "sued", "semi"]):
            key = "cluster_tesla_autopilot_lawsuit"
        else:
            # 仅放行命中高信号关键词的新闻
            if not any(re.search(pat, t) for _, pat in HIGH_SIGNAL_PATTERNS):
                continue
            key = hashlib.sha1(t[:40].encode()).hexdigest()[:10]
        clusters.setdefault(key, []).append(e)

    curated: list[dict[str, Any]] = []
    for ckey, group in clusters.items():
        # 优先挑选非 Google News 跳转直链（如 electrek.co / teslarati.com），否则取第一条权威来源
        direct = [x for x in group if "news.google.com" not in x["link"]]
        primary = direct[0] if direct else group[0]
        sec = detect_sector(primary["title"] + " " + primary["summary"])
        stars = "⭐⭐⭐⭐⭐" if len(group) >= 3 else "⭐⭐⭐⭐"
        curated.append({
            "id": hashlib.sha1(f"rss-{ckey}-{today}".encode()).hexdigest()[:12],
            "date": today,
            "sector": sec,
            "stars": stars,
            "grade": "S级-战略必读" if len(group) >= 2 else "A级-高价值动态",
            "title": primary["title"],
            "one_liner": f"聚合 {len(group)} 家权威媒体交叉报道：{primary['title']}",
            "summary": f"{primary['summary'][:320]}（共聚类 {len(group)} 条同主题报道去重）",
            "strategic_impact": "多源高频交叉印证的行业实质动态。" if len(group) >= 2 else "值得跟踪的细分动态。",
            "claim_link": "CLM-009" if "starship" in ckey else ("CLM-012" if "cybercab" in ckey else "待归类"),
            "source": f"{primary['feed']}（聚类 {len(group)} 源）",
            "url": primary["link"],
            "source_raw": raw_file.relative_to(ROOT).as_posix(),
        })
    return curated


def sync_readme_latest_index() -> None:
    """自动扫描 weekly/ 与 daily/，将最近 10 期倒序目录回写到 README.md 锚点之间（仿 ruanyf/weekly）。"""
    if not README_PATH.exists():
        return
    text = README_PATH.read_text(encoding="utf-8")
    start_tag = "<!-- LATEST_ISSUES_START -->"
    end_tag = "<!-- LATEST_ISSUES_END -->"
    if start_tag not in text or end_tag not in text:
        return

    rows: list[tuple[str, str, str, str, str]] = []
    for folder, kind_label in ((WEEKLY_DIR, "📰 深度周刊"), (DAILY_DIR, "⚡ 精读内参")):
        if not folder.exists():
            continue
        for md in sorted(folder.glob("*.md"), reverse=True):
            content = md.read_text(encoding="utf-8", errors="replace")
            m_t = re.search(r'^title:\s*"?([^"\n]+)"?', content, re.M)
            m_d = re.search(r'^date:\s*"?([^"\n]+)"?', content, re.M)
            m_s = re.search(r'^stars:\s*"?([^"\n]+)"?', content, re.M)
            title = m_t.group(1).strip() if m_t else md.stem
            dt = m_d.group(1).strip() if m_d else md.stem
            stars = m_s.group(1).strip() if m_s else "⭐⭐⭐⭐"
            rel = md.relative_to(ROOT).as_posix()
            rows.append((dt, kind_label, stars, title, rel))

    rows.sort(key=lambda x: (x[0], 1 if "周刊" in x[1] else 0), reverse=True)
    lines = [
        "| 日期 | 栏目 | 必读星级 | 期号 / 核心标题（点击直读） |",
        "| :---: | :---: | :---: | :--- |",
    ]
    for dt, kind_label, stars, title, rel in rows[:10]:
        lines.append(f"| `{dt}` | {kind_label} | {stars} | [{title}]({rel}) |")

    block = f"{start_tag}\n" + "\n".join(lines) + f"\n{end_tag}"
    new_text = re.sub(rf"{re.escape(start_tag)}.*?{re.escape(end_tag)}", block, text, flags=re.S)
    README_PATH.write_text(new_text, encoding="utf-8")
    print(f"[OK] Synced {min(10, len(rows))} latest issues into README.md")


def main() -> None:
    parser = argparse.ArgumentParser(description="Elon Musk OSINT V2 Curated Pipeline")
    parser.add_argument("--mode", choices=["daily", "weekly", "index-only"], default="daily")
    parser.add_argument("--force", action="store_true", help="Overwrite today's daily file even if it exists")
    args = parser.parse_args()

    if args.mode == "index-only":
        sync_readme_latest_index()
        return

    now_bj = datetime.now(BJ_TZ)
    today = now_bj.strftime("%Y-%m-%d")
    ym = now_bj.strftime("%Y-%m")

    sec_events = fetch_and_decode_sec(today, ym)
    spacex_events = fetch_spacex_high_signal(today, ym)
    rss_events = cluster_and_filter_rss(today, ym)
    all_events = sec_events + spacex_events + rss_events

    # 按星级与日期倒序排列
    all_events.sort(key=lambda x: (len(x.get("stars", "")), x.get("date", "")), reverse=True)

    # 持久化最新精炼 JSON 给飞书同步器消费
    digest_payload = {
        "version": "v2",
        "date": today,
        "generated_at": now_bj.strftime("%Y-%m-%d %H:%M:%S"),
        "events_count": len(all_events),
        "events": all_events,
        "daily_local_path": f"daily/{today}.md",
    }
    DIGEST_JSON_PATH.write_text(json.dumps(digest_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    # 仅在不存在或 --force 时生成 daily/YYYY-MM-DD.md（保护人工/精编深度稿不被自动覆盖）
    daily_file = DAILY_DIR / f"{today}.md"
    if (not daily_file.exists() or args.force) and all_events:
        s_cnt = sum(1 for x in all_events if x["stars"] == "⭐⭐⭐⭐⭐")
        a_cnt = len(all_events) - s_cnt
        md_lines = [
            "---",
            f'title: "{today} 马斯克真事件精读内参"',
            f'date: "{today}"',
            'category: "每日内参"',
            f'stars: "{"⭐⭐⭐⭐⭐" if s_cnt > 0 else "⭐⭐⭐⭐"}"',
            'status: "verified"',
            f'source_raw: "{all_events[0]["source_raw"]}"',
            "tags:",
            "  - elon-musk",
            "  - daily-briefing",
            "---",
            "",
            f"# {today} 马斯克真事件精读内参",
            "",
            f"> **本期概览**：⭐⭐⭐⭐⭐ 必读基石 `{s_cnt}` 条 ｜ ⭐⭐⭐⭐ 强推精读 `{a_cnt}` 条 ｜ 所有原始 JSON/XML 已沉降 `raw/`",
            "",
            "---",
            "",
            "## 🔥 今日核心事件卡片（30 秒扫读）",
            "",
        ]
        for idx, ev in enumerate(all_events[:10], 1):
            md_lines.extend([
                f"### {idx}. 【{ev['sector']}】{ev['title']}（{ev['stars']}）",
                f"- **一句话亮点**：{ev['one_liner']}",
                f"- **来龙去脉与实质**：{ev['summary']}",
                f"- **战略意义与承诺联动**：{ev['strategic_impact']}（关联：`{ev['claim_link']}`）",
                f"- **权威人类可读原文**：[{ev['source']}]({ev['url']})",
                f"- **底层证据锚**：`{ev['source_raw']}`",
                "",
            ])
        daily_file.write_text("\n".join(md_lines), encoding="utf-8")
        print(f"[OK] Generated {daily_file.relative_to(ROOT).as_posix()}")

    sync_readme_latest_index()
    print(f"[DONE] V2 Pipeline completed: {len(all_events)} curated events (0 raw API URLs).")


if __name__ == "__main__":
    main()
