# -*- coding: utf-8 -*-
"""
埃隆·马斯克 (Elon Musk) 每日全渠道高信号开源情报 (OSINT) 自动采集、去重、S/A/C 分级与归档引擎。
- 零 API Key 即可开箱实跑：直连 SEC EDGAR 官方监管 API、Launch Library 2 SpaceX 发射 API、
  权威航天/新能源/财经 RSS，并内置 YouTube 字幕提取模块。
- 预留云端大模型增强插槽：设置 OPENAI_API_KEY / DEEPSEEK_API_KEY / GEMINI_API_KEY 后自动启用 LLM 深度双语摘要。
- 同时兼容本机 Windows (`uv run --python 3.12`) 与 GitHub Actions 云端每日 08:30 无人值守运行。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

import feedparser
import requests

# 支持本地路径与 GitHub Actions 相对路径自动适配
SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent
DATA_DIR = ROOT / "data"
SEEN_PATH = DATA_DIR / "seen_items.json"
DIGEST_JSON_PATH = DATA_DIR / "latest_daily_digest.json"
BRIEF_DIR = ROOT / "01_每日高信号情报简报"
ARCHIVE_SEC_DIR = ROOT / "02_全渠道动态归档" / "SEC_监管与财报"
ARCHIVE_SPACEX_DIR = ROOT / "02_全渠道动态归档" / "SpaceX_发射与星链"
ARCHIVE_NEWS_DIR = ROOT / "02_全渠道动态归档" / "官方博客与新闻"
ARCHIVE_X_DIR = ROOT / "02_全渠道动态归档" / "X_动态"
MOC_PATH = ROOT / "00_总控导航与MOC" / "00_埃隆马斯克情报总控台_MOC.md"

BJ_TZ = timezone(timedelta(hours=8))

SEC_HEADERS = {
    "User-Agent": "ElonMuskOSINTVault/1.0 (baklarlren@gmail.com)",
    "Accept-Encoding": "gzip, deflate",
}
WEB_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) ElonMuskOSINTVault/1.0",
}

# 高价值权威 RSS 订阅矩阵（可自由追加 RSSHub 自建 X 路由）
RSS_FEEDS: list[dict[str, str]] = [
    {
        "name": "Google News - Elon Musk & 六大公司重磅",
        "url": "https://news.google.com/rss/search?q=(%22Elon+Musk%22+OR+SpaceX+OR+Starship+OR+xAI+OR+Neuralink+OR+Optimus+OR+Cybercab)+when:3d&hl=en-US&gl=US&ceid=US:en",
        "default_sector": "全生态综合",
        "must_match_musk": "no",
    },
    {
        "name": "Google News 中文 - 埃隆马斯克动态",
        "url": "https://news.google.com/rss/search?q=(%E9%A9%AC%E6%96%AF%E5%85%8B+OR+SpaceX+OR+%E6%98%9F%E8%88%B0+OR+xAI+OR+Neuralink+OR+Optimus)+when:3d&hl=zh-CN&gl=CN&ceid=CN:zh-Hans",
        "default_sector": "全生态综合",
        "must_match_musk": "no",
    },
    {
        "name": "NASASpaceflight (NSF 航天工程深度)",
        "url": "https://www.nasaspaceflight.com/feed/",
        "default_sector": "SpaceX",
        "must_match_musk": "yes",
    },
    {
        "name": "Electrek (Tesla / 储能 / 智驾快讯)",
        "url": "https://electrek.co/feed/",
        "default_sector": "Tesla",
        "must_match_musk": "yes",
    },
    {
        "name": "Ars Technica Science (Eric Berger 航天专栏)",
        "url": "https://feeds.arstechnica.com/arstechnica/science",
        "default_sector": "SpaceX",
        "must_match_musk": "yes",
    },
]

MUSK_CORE_RE = re.compile(
    r"(elon\s*musk|马斯克|spacex|starship|星舰|starlink|星链|tesla|特斯拉|cybercab|robotaxi|optimus|擎天柱|megapack|fsd|xai|grok|neuralink|boring\s*company|colossus|blindsight)",
    re.IGNORECASE,
)

S_LEVEL_RE = re.compile(
    r"(10-k|10-q|8-k|form\s*4|def\s*14a|ipo|acquisition|收购|合并|launch|发射|starship|星舰|flight\s*\d|grok\s*\d|agi|optimus|cybercab|robotaxi|fsd|neuralink|fda|faa|fcc|billion|trillion|万亿|百亿|earnings|财报|交付|factory|超级工厂|megapack|100gw|太空数据中心|colossus)",
    re.IGNORECASE,
)

C_NOISE_RE = re.compile(
    r"(meme|celebrity|girlfriend|dating|gossip|diablo\s*4|poe2|drama|tweeted\s+a\s+emoji|八卦|绯闻|吐槽)",
    re.IGNORECASE,
)


def make_id(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="ignore")).hexdigest()[:16]


def clean_html(raw: str) -> str:
    if not raw:
        return ""
    txt = re.sub(r"<[^>]+>", " ", raw)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt[:420]


def detect_sector(text: str, default: str = "全生态综合") -> str:
    low = text.lower()
    if any(k in low for k in ["10-k", "10-q", "8-k", "form 4", "sec edgar", "def 14a", "filing"]):
        return "SEC监管"
    if any(k in low for k in ["starship", "spacex", "falcon", "starlink", "星舰", "猎鹰", "星链", "faa"]):
        return "SpaceX"
    if any(k in low for k in ["xai", "grok", "colossus", "agi"]):
        return "xAI"
    if any(k in low for k in ["neuralink", "blindsight", "脑机"]):
        return "Neuralink"
    if any(k in low for k in ["boring company", "lvcc loop", "无聊公司"]):
        return "Boring"
    if any(k in low for k in ["tesla", "特斯拉", "fsd", "optimus", "cybercab", "robotaxi", "megapack", "4680", "tsla"]):
        return "Tesla"
    if any(k in low for k in ["twitter", "x.com", "x platform"]):
        return "X"
    return default


def grade_signal(item: dict[str, Any]) -> str:
    if item.get("force_grade"):
        return item["force_grade"]
    blob = f"{item.get('title', '')} {item.get('summary', '')}"
    if C_NOISE_RE.search(blob) and not S_LEVEL_RE.search(blob):
        return "C级-噪音折叠"
    if S_LEVEL_RE.search(blob):
        return "S级-战略必读"
    return "A级-高价值动态"


def fetch_sec_edgar(health: list[dict]) -> list[dict]:
    """直连美国 SEC EDGAR 官方 Submissions API 抓取 Tesla (0001318605) 与 Elon Musk (0001494730) 最新监管文件。"""
    items: list[dict] = []
    targets = [
        ("Tesla Inc.", "0001318605", {"10-K", "10-Q", "8-K", "DEF 14A", "4", "SC 13G", "SC 13D"}),
        ("Elon Musk (个人监管申报)", "0001494730", {"4", "SC 13D", "SC 13D/A", "SC 13G", "144"}),
    ]
    for entity_name, cik, wanted_forms in targets:
        url = f"https://data.sec.gov/submissions/CIK{cik}.json"
        try:
            resp = requests.get(url, headers=SEC_HEADERS, timeout=20)
            resp.raise_for_status()
            data = resp.json()
            recent = data.get("filings", {}).get("recent", {})
            forms = recent.get("form", [])
            dates = recent.get("filingDate", [])
            accs = recent.get("accessionNumber", [])
            docs = recent.get("primaryDocument", [])
            descs = recent.get("primaryDocDescription", [])

            picked = 0
            cik_num = str(int(cik))
            for i in range(min(len(forms), 80)):
                form = forms[i]
                if form not in wanted_forms:
                    continue
                fdate = dates[i]
                acc_raw = accs[i]
                acc_nodash = acc_raw.replace("-", "")
                pdoc = docs[i] if i < len(docs) else ""
                pdesc = descs[i] if i < len(descs) else ""
                doc_url = (
                    f"https://www.sec.gov/Archives/edgar/data/{cik_num}/{acc_nodash}/{pdoc}"
                    if pdoc
                    else f"https://www.sec.gov/edgar/browse/?CIK={cik}"
                )
                title = f"[SEC {form}] {entity_name} 官方监管申报 ({fdate})"
                summary = (
                    f"美国证监会 EDGAR 实测直取：{entity_name} (CIK {cik}) 于 {fdate} 递交 {form} 文件"
                    f"（编号 {acc_raw}，说明：{pdesc or form}）。硬核法律效力一手监管源，请对照核验财务/股权/高管激励变动。"
                )
                items.append(
                    {
                        "id": make_id(f"sec:{cik}:{acc_raw}"),
                        "title": title,
                        "date": fdate,
                        "sector": "SEC监管",
                        "source": f"SEC EDGAR ({entity_name})",
                        "url": doc_url,
                        "summary": summary,
                        "force_grade": "S级-战略必读",
                        "bucket": "sec",
                    }
                )
                picked += 1
                if picked >= 5:
                    break
            health.append({"source": f"SEC EDGAR {entity_name}", "status": "OK", "count": picked})
        except Exception as exc:
            health.append({"source": f"SEC EDGAR {entity_name}", "status": f"ERROR: {str(exc)[:100]}", "count": 0})
    return items


def fetch_spacex_launches(health: list[dict]) -> list[dict]:
    """直连 The Space Devs Launch Library 2 公开 API 抓取 SpaceX 最新即将发射与已完成任务实况。"""
    items: list[dict] = []
    endpoints = [
        ("upcoming", "https://ll.thespacedevs.com/2.2.0/launch/upcoming/?search=SpaceX&limit=5", "即将发射"),
        ("previous", "https://ll.thespacedevs.com/2.2.0/launch/previous/?search=SpaceX&limit=5", "近期已飞"),
    ]
    for tag, url, label in endpoints:
        try:
            resp = requests.get(url, headers=WEB_HEADERS, timeout=20)
            resp.raise_for_status()
            results = resp.json().get("results", [])
            for r in results:
                name = r.get("name", "SpaceX Mission")
                net = (r.get("net") or "")[:16].replace("T", " ")
                fdate = (r.get("net") or datetime.now(BJ_TZ).strftime("%Y-%m-%d"))[:10]
                status_name = (r.get("status") or {}).get("name", "Unknown")
                mission = r.get("mission") or {}
                mdesc = (mission.get("description") or "SpaceX 轨道任务")[:260]
                pad = (r.get("pad") or {}).get("name", "Unknown Pad")
                link = r.get("url") or "https://www.spacex.com/launches/"
                is_starship = "starship" in name.lower()
                items.append(
                    {
                        "id": make_id(f"spacex:{r.get('id', name)}"),
                        "title": f"[SpaceX {label}] {name} ({status_name})",
                        "date": fdate,
                        "sector": "SpaceX",
                        "source": "Launch Library 2 (SpaceX 官方任务追踪)",
                        "url": link,
                        "summary": f"发射窗口(UTC)：{net} | 状态：{status_name} | 发射台：{pad}。任务概述：{mdesc}",
                        "force_grade": "S级-战略必读" if is_starship or tag == "upcoming" else "A级-高价值动态",
                        "bucket": "spacex",
                    }
                )
            health.append({"source": f"Launch Library 2 ({label})", "status": "OK", "count": len(results)})
        except Exception as exc:
            health.append({"source": f"Launch Library 2 ({label})", "status": f"ERROR: {str(exc)[:100]}", "count": 0})
    return items


def fetch_rss_feeds(health: list[dict]) -> list[dict]:
    """拉取权威航天/新能源/财经媒体及用户可选自定义 X RSSHub 订阅源。"""
    items: list[dict] = []
    feeds = list(RSS_FEEDS)
    extra_x_rss = os.environ.get("X_RSSHUB_URLS", "").strip()
    if extra_x_rss:
        for idx, u in enumerate(extra_x_rss.split(","), start=1):
            u = u.strip()
            if u:
                feeds.append({"name": f"X RSSHub 自建源 #{idx}", "url": u, "default_sector": "X", "must_match_musk": "no"})

    for cfg in feeds:
        try:
            resp = requests.get(cfg["url"], headers=WEB_HEADERS, timeout=20)
            resp.raise_for_status()
            parsed = feedparser.parse(resp.content)
            picked = 0
            for entry in parsed.entries[:25]:
                title = (entry.get("title") or "").strip()
                link = (entry.get("link") or "").strip()
                summary = clean_html(entry.get("summary") or entry.get("description") or "")
                blob = f"{title} {summary}"
                if cfg["must_match_musk"] == "yes" and not MUSK_CORE_RE.search(blob):
                    continue
                pub_dt = datetime.now(BJ_TZ).strftime("%Y-%m-%d")
                if entry.get("published_parsed"):
                    try:
                        pub_dt = datetime(*entry.published_parsed[:3]).strftime("%Y-%m-%d")
                    except Exception:
                        pass
                sector = detect_sector(blob, cfg["default_sector"])
                items.append(
                    {
                        "id": make_id(f"rss:{title.lower()[:90]}"),
                        "title": title,
                        "date": pub_dt,
                        "sector": sector,
                        "source": cfg["name"],
                        "url": link,
                        "summary": summary or title,
                        "bucket": "x" if cfg["default_sector"] == "X" else "news",
                    }
                )
                picked += 1
                if picked >= 6:
                    break
            health.append({"source": cfg["name"], "status": "OK", "count": picked})
        except Exception as exc:
            health.append({"source": cfg["name"], "status": f"ERROR: {str(exc)[:100]}", "count": 0})
    return items


def fetch_youtube_transcript(video_id: str, languages: tuple[str, ...] = ("zh-Hans", "zh", "en")) -> list[dict] | None:
    """内置免 GPU YouTube 多轨带时间戳字幕提取模块，供长访谈快速文字化调用。"""
    try:
        from youtube_transcript_api import YouTubeTranscriptApi

        ytt = YouTubeTranscriptApi()
        fetched = ytt.fetch(video_id, languages=list(languages))
        return [{"start": round(s.start, 1), "text": s.text} for s in fetched]
    except Exception:
        return None


def optional_llm_enhance(s_items: list[dict], a_items: list[dict]) -> str | None:
    """若配置了 LLM_API_KEY / DEEPSEEK_API_KEY / OPENAI_API_KEY，自动生成深度高管简评。"""
    api_key = os.environ.get("LLM_API_KEY") or os.environ.get("DEEPSEEK_API_KEY") or os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return None
    base_url = os.environ.get("LLM_BASE_URL") or (
        "https://api.deepseek.com/v1" if os.environ.get("DEEPSEEK_API_KEY") else "https://api.openai.com/v1"
    )
    model = os.environ.get("LLM_MODEL") or ("deepseek-chat" if "deepseek" in base_url else "gpt-4o-mini")
    lines = [f"- [{x['grade']}][{x['sector']}] {x['title']} ({x['date']}): {x['summary'][:140]}" for x in (s_items[:12] + a_items[:8])]
    prompt = (
        "你是顶级科技情报分析师，请基于以下今日实测抓取的埃隆·马斯克全渠道动态，用高密度简体中文输出：\n"
        "1) 3 条今日最核心战略洞察；2) 是否涉及既有时间表承诺（FSD/星舰/Optimus/Grok/财务目标）的新进展或变化。\n\n"
        + "\n".join(lines)
    )
    try:
        r = requests.post(
            f"{base_url.rstrip('/')}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.2},
            timeout=35,
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"].strip()
    except Exception as exc:
        return f"（云端 LLM 增强调用异常，已自动回退零 Key 规则提炼：{exc}）"


def write_outputs(today_str: str, items: list[dict], health: list[dict], llm_brief: str | None) -> dict:
    for d in [DATA_DIR, BRIEF_DIR, ARCHIVE_SEC_DIR, ARCHIVE_SPACEX_DIR, ARCHIVE_NEWS_DIR, ARCHIVE_X_DIR, MOC_PATH.parent]:
        d.mkdir(parents=True, exist_ok=True)

    s_items = [x for x in items if x["grade"] == "S级-战略必读"]
    a_items = [x for x in items if x["grade"] == "A级-高价值动态"]
    c_items = [x for x in items if x["grade"] == "C级-噪音折叠"]
    sectors = sorted({x["sector"] for x in s_items + a_items})

    # 1. Write Today's Obsidian Daily Briefing Markdown
    brief_path = BRIEF_DIR / f"{today_str}_马斯克全渠道高信号情报早报.md"
    now_str = datetime.now(BJ_TZ).strftime("%Y-%m-%d %H:%M:%S")
    md = [
        "---",
        f'title: "{today_str} 埃隆·马斯克全渠道高信号情报早报"',
        f'date: "{today_str}"',
        f'generated_at: "{now_str}"',
        f"signal_s_count: {len(s_items)}",
        f"signal_a_count: {len(a_items)}",
        f"noise_c_filtered: {len(c_items)}",
        "companies:",
        *[f"  - {sec}" for sec in (sectors or ["全生态综合"])],
        "feishu_synced: false",
        "tags:",
        "  - elon-musk",
        "  - daily-briefing",
        "  - osint",
        "---",
        "",
        f"# {today_str} 埃隆·马斯克 (Elon Musk) 全渠道高信号情报早报",
        "",
        f"> **采集引擎状态**：实测抓取完成于 `{now_str}`（北京时间） | **S 级必读 `{len(s_items)}` 条** · **A 级动态 `{len(a_items)}` 条** · **已降噪折叠 C 级 `{len(c_items)}` 条**",
        "> 关联入口：[[00_埃隆马斯克情报总控台_MOC]] · [[埃隆马斯克预测与承诺追溯总表]] · [[马斯克帝国六大公司战略协同与生态飞轮]]",
        "",
    ]

    if llm_brief:
        md += ["## 🧠 AI 战略洞察与言行核验摘要", "", llm_brief, ""]

    md += ["## 🔥 S 级战略必读（监管申报 / 发射里程碑 / 核心技术与资本动向）", ""]
    if s_items:
        for idx, x in enumerate(s_items, start=1):
            md.append(f"### {idx}. [{x['sector']}] {x['title']}")
            md.append(f"- **日期与信源**：`{x['date']}` | {x['source']}")
            md.append(f"- **核心提炼**：{x['summary']}")
            md.append(f"- **一手原文**：<{x['url']}>")
            md.append("")
    else:
        md.append("今日暂无新增 S 级重磅触发条目。\n")

    md += ["## ⚡ A 级高价值动态（行业追踪 / 供应链 / 生态进展）", ""]
    if a_items:
        for x in a_items:
            md.append(f"- **[{x['sector']}] [{x['title']}]({x['url']})**（`{x['date']}` · {x['source']}）")
            md.append(f"  > {x['summary'][:200]}")
        md.append("")
    else:
        md.append("今日暂无新增 A 级动态。\n")

    md += ["## 🩺 采集信源健康状态监控（防静默断流）", "", "| 信源名称 | 状态 | 本次捕获数 |", "| :--- | :--- | :---: |"]
    for h in health:
        icon = "✅" if h["status"] == "OK" else "⚠️"
        md.append(f"| {h['source']} | {icon} {h['status']} | {h['count']} |")
    md.append("")

    brief_path.write_text("\n".join(md), encoding="utf-8")

    # 2. Write domain-specific archive snapshots under 02_全渠道动态归档/
    sec_list = [x for x in items if x.get("bucket") == "sec"]
    if sec_list:
        sec_md = [
            f"---\ntitle: \"{today_str} SEC EDGAR 官方监管申报归档\"\ndate: \"{today_str}\"\ntags: [elon-musk, sec-edgar]\n---\n",
            f"# {today_str} SEC EDGAR 官方监管申报实测归档\n",
            "| 申报日期 | 信源实体 | 标题 | 官方直达链接 |",
            "| :--- | :--- | :--- | :--- |",
        ]
        for x in sec_list:
            sec_md.append(f"| {x['date']} | {x['source']} | {x['title']} | [查看 SEC 原件]({x['url']}) |")
        (ARCHIVE_SEC_DIR / f"{today_str}_SEC_EDGAR_监管快照.md").write_text("\n".join(sec_md) + "\n", encoding="utf-8")

    spx_list = [x for x in items if x.get("bucket") == "spacex"]
    if spx_list:
        spx_md = [
            f"---\ntitle: \"{today_str} SpaceX 发射任务实时归档\"\ndate: \"{today_str}\"\ntags: [elon-musk, spacex, launches]\n---\n",
            f"# {today_str} SpaceX 发射任务实时快照（Launch Library 2）\n",
        ]
        for x in spx_list:
            spx_md.append(f"- **{x['title']}** (`{x['date']}`)\n  - {x['summary']}\n  - 详情：{x['url']}")
        (ARCHIVE_SPACEX_DIR / f"{today_str}_SpaceX_发射任务快照.md").write_text("\n".join(spx_md) + "\n", encoding="utf-8")

    news_list = [x for x in items if x.get("bucket") in ("news", "x") and x["grade"] != "C级-噪音折叠"]
    if news_list:
        news_md = [
            f"---\ntitle: \"{today_str} 全网权威新闻与生态动态归档\"\ndate: \"{today_str}\"\ntags: [elon-musk, news-archive]\n---\n",
            f"# {today_str} 马斯克全生态权威报道归档\n",
        ]
        for x in news_list:
            news_md.append(f"- **[{x['grade']}][{x['sector']}]** [{x['title']}]({x['url']}) — `{x['date']}` ({x['source']})\n  > {x['summary'][:220]}")
        (ARCHIVE_NEWS_DIR / f"{today_str}_全网权威报道归档.md").write_text("\n".join(news_md) + "\n", encoding="utf-8")

    # 3. Update Obsidian MOC Dashboard
    moc_content = f"""---
title: "埃隆·马斯克 (Elon Musk) 全生命周期情报总控台 (MOC)"
updated: "{now_str}"
tags:
  - elon-musk
  - MOC
  - dashboard
---

# 🚀 埃隆·马斯克 (Elon Musk) 全生命周期情报总控台

> **单一数据源（SSOT）核心**：`本地 D 盘 = Obsidian Vault = GitHub 公开库` → 单向同步分发至 `飞书知识库 + 4 表多维表格 + 专属早报群`。
> **最近采集更新**：`{now_str}`（今日 S 级 `{len(s_items)}` 条 / A 级 `{len(a_items)}` 条）

## 1. 每日高信号情报入口
- 🗞️ **最新每日早报**：[[{today_str}_马斯克全渠道高信号情报早报]]
- 🏛️ **SEC 监管申报归档**：[[{today_str}_SEC_EDGAR_监管快照]]
- 🛸 **SpaceX 发射任务追踪**：[[{today_str}_SpaceX_发射任务快照]]
- 🌐 **全网权威新闻档案**：[[{today_str}_全网权威报道归档]]

## 2. 言行追溯与人物深度原子库（拆解自原飞书 4 万字档案）
- ⚖️ **言行兑现核验账本**：[[埃隆马斯克预测与承诺追溯总表]]（追踪 FSD / 星舰 / Optimus / AGI / 万亿薪酬 / 100GW 太空算力）
- ⏳ **全生命周期时间轴**：[[1971-2026_马斯克全生命周期关键节点时间轴]]
- 🧭 **帝国商业与能源飞轮**：[[马斯克帝国六大公司战略协同与生态飞轮]]
- 🔧 **方法论与第一性原理**：[[第一性原理_五步工作法与白痴指数实战案例集]]
- 💬 **经典金句分类总库**：[[马斯克经典金句分类总库_创业_物理_工程_未来]]

## 3. 视频策划、飞书历史原档与开源武器宝典
- 🎬 **B 站长视频研究思路**：[[埃隆·马斯克了解思路]] · [[埃隆·马斯克相关信息了解提示词]]
- 📦 **4 万字历史素材原档**：[[埃隆·马斯克内容]] · [[趋势提炼]] · [[观点预测]]
- 🗂️ **泛科技跨界参考归档**：`99_泛科技灵感参考/`（费米悖论 / Moltbot / 内容选题 / 论文网站）
- 📊 **GitHub 全周期开源宝库 Excel**：根目录 `GitHub_埃隆马斯克全渠道追踪与四端同步_全周期宝库全景图.xlsx`

## 4. Dataview 动态看板（安装 Obsidian Dataview 插件后自动渲染）

```dataview
TABLE date AS "日期", signal_s_count AS "S级必读", signal_a_count AS "A级动态", companies AS "覆盖板块"
FROM "01_每日高信号情报简报"
SORT date DESC
LIMIT 14
```
"""
    MOC_PATH.write_text(moc_content, encoding="utf-8")

    # 4. Save structured JSON digest for Feishu sync & push
    digest = {
        "date": today_str,
        "generated_at": now_str,
        "briefing_local_path": str(brief_path.relative_to(ROOT)),
        "counts": {"s": len(s_items), "a": len(a_items), "c": len(c_items), "total": len(items)},
        "llm_brief": llm_brief,
        "s_items": s_items,
        "a_items": a_items,
        "c_items": c_items,
        "health": health,
    }
    DIGEST_JSON_PATH.write_text(json.dumps(digest, ensure_ascii=False, indent=2), encoding="utf-8")
    return digest


def push_feishu_webhook_if_configured(digest: dict) -> None:
    """若 GitHub Actions 或本机配置了 FEISHU_WEBHOOK_URL，自动发送纯文本/富文本每日早报。"""
    webhook = os.environ.get("FEISHU_WEBHOOK_URL", "").strip()
    if not webhook:
        return
    s_top = digest["s_items"][:6]
    a_top = digest["a_items"][:4]
    lines = [
        f"🚀 埃隆·马斯克 (Elon Musk) 每日高信号情报早报｜{digest['date']}",
        f"S级必读: {digest['counts']['s']} 条 | A级动态: {digest['counts']['a']} 条 | 降噪过滤: {digest['counts']['c']} 条",
        "",
        "【🔥 S 级战略必读】",
    ]
    for i, x in enumerate(s_top, 1):
        lines.append(f"{i}. [{x['sector']}] {x['title']}\n   链接: {x['url']}")
    if a_top:
        lines.append("\n【⚡ A 级高价值动态】")
        for x in a_top:
            lines.append(f"- [{x['sector']}] {x['title']} ({x['url']})")
    payload = {"msg_type": "text", "content": {"text": "\n".join(lines)}}
    try:
        r = requests.post(webhook, json=payload, timeout=15)
        print(f"[OK] Feishu Webhook push HTTP {r.status_code}")
    except Exception as exc:
        print(f"[WARN] Feishu Webhook push failed: {exc}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Elon Musk Daily OSINT Pipeline")
    parser.add_argument("--ignore-seen", action="store_true", help="Ignore seen_items.json deduplication ledger")
    args = parser.parse_args()

    today_str = datetime.now(BJ_TZ).strftime("%Y-%m-%d")
    health: list[dict] = []

    raw_items: list[dict] = []
    raw_items.extend(fetch_sec_edgar(health))
    raw_items.extend(fetch_spacex_launches(health))
    raw_items.extend(fetch_rss_feeds(health))

    seen: set[str] = set()
    if SEEN_PATH.exists() and not args.ignore_seen:
        try:
            seen = set(json.loads(SEEN_PATH.read_text(encoding="utf-8")))
        except Exception:
            seen = set()

    # Dedup within batch and against ledger
    final_items: list[dict] = []
    batch_ids: set[str] = set()
    for it in raw_items:
        iid = it["id"]
        if iid in batch_ids:
            continue
        batch_ids.add(iid)
        if not args.ignore_seen and iid in seen:
            continue
        it["grade"] = grade_signal(it)
        final_items.append(it)
        seen.add(iid)

    # Sort: S -> A -> C, then date desc
    grade_order = {"S级-战略必读": 0, "A级-高价值动态": 1, "C级-噪音折叠": 2}
    final_items.sort(key=lambda x: (grade_order.get(x["grade"], 9), x.get("date", "")), reverse=False)
    final_items.sort(key=lambda x: grade_order.get(x["grade"], 9))

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    SEEN_PATH.write_text(json.dumps(sorted(seen), ensure_ascii=False, indent=2), encoding="utf-8")

    s_list = [x for x in final_items if x["grade"] == "S级-战略必读"]
    a_list = [x for x in final_items if x["grade"] == "A级-高价值动态"]
    llm_brief = optional_llm_enhance(s_list, a_list)
    digest = write_outputs(today_str, final_items, health, llm_brief)
    push_feishu_webhook_if_configured(digest)

    print("=== DAILY MUSK OSINT PIPELINE SUMMARY ===")
    print(f"Date    : {today_str}")
    print(f"Captured: Total={digest['counts']['total']} (S={digest['counts']['s']}, A={digest['counts']['a']}, C={digest['counts']['c']})")
    for h in health:
        print(f"  - {h['source']}: {h['status']} ({h['count']})")
    print(f"Briefing: {BRIEF_DIR / f'{today_str}_马斯克全渠道高信号情报早报.md'}")


if __name__ == "__main__":
    main()
