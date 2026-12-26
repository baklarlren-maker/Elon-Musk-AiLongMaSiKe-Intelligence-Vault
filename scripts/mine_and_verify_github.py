# -*- coding: utf-8 -*-
"""
GitHub 全周期开源情报与四端同步宝库挖掘 + 零编造 API 真实核验引擎。
- 仅通过已认证的 gh.cmd 调用 GitHub REST/Search API（绝不打印或暴露任何 Token）。
- 逐库调用 GET /repos/{owner}/{repo} 精确核验真实 subscribers_count（Watchers），
  严禁将 watchers_count（等于 Stars）误填入真实查看数列。
- 支持断点缓存（data/github_api_raw_cache.json）与全量刷新（--refresh）。
"""
from __future__ import annotations

import argparse
import base64
import json
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
import shutil as _shutil
GH_CMD = Path(_shutil.which("gh") or (Path.home() / ".gemini" / "config" / "plugins" / "github" / "skills" / "github" / "scripts" / "gh.cmd"))
CACHE_PATH = ROOT / "data" / "github_api_raw_cache.json"
OUT_PATH = ROOT / "data" / "github_verified_repos.json"

# 9 大一级方向标准名称
DIR_01 = "01_X(Twitter)深度采集与去噪"
DIR_02 = "02_播客视频下载与多语转写"
DIR_03 = "03_马斯克生态与硬核OSINT"
DIR_04 = "04_网页监控RSS与正文清洗"
DIR_05 = "05_AI总结提炼与追溯RAG"
DIR_06 = "06_Obsidian生态与本地自动化"
DIR_07 = "07_飞书开放平台与多维同步"
DIR_08 = "08_工作流编排与多端调度"
DIR_09 = "09_Awesome导航与专题数据宝库"

# 精选核心种子库（按 9 大方向分组，后续还将叠加 live search 与 Awesome 递归发现）
SEED_REPOS: dict[str, list[str]] = {
    DIR_01: [
        "DIYgod/RSSHub",
        "RSS-Bridge/rss-bridge",
        "zedeus/nitter",
        "d60/twikit",
        "vladkens/twscrape",
        "prinsss/twitter-web-exporter",
        "EltonChou/TwitterMediaHarvest",
        "mikf/gallery-dl",
        "tweepy/tweepy",
        "JustAnotherArchivist/snscrape",
        "timhutton/twitter-archive-parser",
        "bellingcat/auto-archiver",
        "xdevplatform/twitter-api-typescript-sdk",
        "the-convocation/twitter-scraper",
        "X-Data-Initiative/ticketing",
        "steipete/bird",
    ],
    DIR_02: [
        "yt-dlp/yt-dlp",
        "m-bain/whisperX",
        "SYSTRAN/faster-whisper",
        "pyannote/pyannote-audio",
        "ggml-org/whisper.cpp",
        "openai/whisper",
        "jdepoix/youtube-transcript-api",
        "WEIFENG2333/VideoCaptioner",
        "Collabora/WhisperLive",
        "jianchang512/pyvideotrans",
        "linto-ai/whisper-timestamped",
        "MahmoudAshraf97/whisper-diarization",
        "Vaibhavs10/insanely-fast-whisper",
        "chidiwilliams/buzz",
        "thewh1teagle/vibe",
        "modelscope/FunASR",
        "SubtitleEdit/subtitleedit",
    ],
    DIR_03: [
        "dgunning/edgartools",
        "jadchaar/sec-edgar-downloader",
        "sec-edgar/sec-edgar",
        "r-spacex/SpaceX-API",
        "TheSpaceDevs/launchlibrary2",
        "xai-org/grok-1",
        "xai-org/xai-sdk-python",
        "teslamotors/vehicle-command",
        "teslamate-org/teslamate",
        "commaai/openpilot",
        "OpenBB-finance/OpenBB",
        "ranaroussi/yfinance",
        "brandon-rhodes/python-skyfield",
        "sparky8512/starlink-grpc-tools",
        "wiedehopf/tar1090",
        "sherlock-project/sherlock",
        "smicallef/spiderfoot",
        "AI4Finance-Foundation/FinGPT",
        "virattt/ai-hedge-fund",
        "gdeltproject/GDELT-Global-Knowledge-Graph",
    ],
    DIR_04: [
        "dgtlmoon/changedetection.io",
        "mborsetti/webchanges",
        "unclecode/crawl4ai",
        "microsoft/markitdown",
        "jina-ai/reader",
        "adbar/trafilatura",
        "kepano/defuddle",
        "mendableai/firecrawl",
        "miniflux/v2",
        "FreshRSS/FreshRSS",
        "RSSNext/Folo",
        "kurtmckee/feedparser",
        "ScrapeGraphAI/Scrapegraph-ai",
        "apify/crawlee",
        "ArchiveBox/ArchiveBox",
        "karakeep-app/karakeep",
        "mozilla/readability",
        "microsoft/playwright",
        "browser-use/browser-use",
    ],
    DIR_05: [
        "microsoft/graphrag",
        "HKUDS/LightRAG",
        "getzep/graphiti",
        "topoteretes/cognee",
        "khoj-ai/khoj",
        "lfnovo/open-notebook",
        "infiniflow/ragflow",
        "mintplex-labs/anything-llm",
        "jxnl/instructor",
        "mem0ai/mem0",
        "run-llama/llama_index",
        "deepset-ai/haystack",
        "chroma-core/chroma",
        "qdrant/qdrant",
        "ollama/ollama",
        "stanford-oval/storm",
        "assafelovic/gpt-researcher",
        "google/langextract",
        "pathwaycom/pathway",
    ],
    DIR_06: [
        "Vinzent03/obsidian-git",
        "blacksmithgu/obsidian-dataview",
        "SilentVoid13/Templater",
        "brianpetro/obsidian-smart-connections",
        "logancyang/obsidian-copilot",
        "coddingtonbear/obsidian-local-rest-api",
        "obsidianmd/obsidian-clipper",
        "obsidianmd/json-canvas",
        "jackyzha0/quartz",
        "chhoumann/quickadd",
        "marcusolsson/obsidian-projects",
        "mgmeyers/obsidian-kanban",
        "obsidian-tasks-group/obsidian-tasks",
        "zsviczian/obsidian-excalidraw-plugin",
        "nikdanilov/whisper-obsidian-plugin",
        "Darakah/timelines",
        "joethei/obsidian-rss",
        "kepano/obsidian-minimal",
    ],
    DIR_07: [
        "larksuite/oapi-sdk-python",
        "larksuite/oapi-sdk-nodejs",
        "larksuite/oapi-sdk-go",
        "larksuite/lark-openapi-mcp",
        "Wsine/feishu2md",
        "CatchZeng/feishu2md",
        "longbridge/feishu-pages",
        "feishu-doc/feishu-docx",
        "chyroc/lark",
        "go-lark/lark",
        "bestony/feishu-cli",
        "Larksuite/oapi-sdk-java",
        "Leizhenpeng/feishu-chatgpt",
        "connectAI-E/Feishu-OpenAI",
        "shiyuecamus/obsidian-feishu-sync",
        "vincer2040/obsidian-to-feishu",
    ],
    DIR_08: [
        "n8n-io/n8n",
        "windmill-labs/windmill",
        "langgenius/dify",
        "activepieces/activepieces",
        "PrefectHQ/prefect",
        "kestra-io/kestra",
        "syncthing/syncthing",
        "rclone/rclone",
        "huginn/huginn",
        "githubocto/flat",
        "astral-sh/uv",
        "triggerdotdev/trigger.dev",
        "temporalio/temporal",
        "simstudioai/sim",
        "apache/airflow",
    ],
    DIR_09: [
        "jivoi/awesome-osint",
        "sindresorhus/awesome",
        "kmaasrud/awesome-obsidian",
        "obsidian-community/obsidian-hub",
        "plenaryapp/awesome-rss-feeds",
        "AboutRSS/ALL-about-RSS",
        "Lorien/awesome-web-scraping",
        "e2b-dev/awesome-ai-agents",
        "Shubhamsaboo/awesome-llm-apps",
        "aishwaryanr/awesome-generative-ai-guide",
        "awesome-selfhosted/awesome-selfhosted",
        "public-apis/public-apis",
        "wilsonfreitas/awesome-quant",
        "enescingoz/awesome-n8n-templates",
        "kyrolabs/awesome-langchain",
        "Hannibal046/Awesome-LLM",
        "yzfly/Awesome-MCP-ZH",
        "punkpeye/awesome-mcp-servers",
        "f/awesome-chatgpt-prompts",
        "vinta/awesome-python",
        "trimstray/the-book-of-secret-knowledge",
        "DataTalksClub/llm-zoomcamp",
    ],
}

# 主动定向搜索公式（补充新晋黑马、飞书/Obsidian 垂直同步库、马斯克/SpaceX/SEC 专题库与 Awesome 榜单）
SEARCH_QUERIES: list[tuple[str, str, int]] = [
    (DIR_07, "feishu markdown OR docx OR wiki OR bitable stars:>30", 12),
    (DIR_07, "obsidian feishu OR lark sync stars:>10", 10),
    (DIR_07, "larksuite OR feishu bot webhook stars:>80", 8),
    (DIR_03, "elon musk tweets OR dataset OR archive stars:>20", 10),
    (DIR_03, "spacex launch OR starlink api OR tracker stars:>100", 10),
    (DIR_03, "sec edgar filing parser python stars:>150", 8),
    (DIR_01, "twitter OR x scraper OR archiver pushed:>=2025-06-01 stars:>200", 10),
    (DIR_02, "whisper speaker diarization OR subtitle pushed:>=2025-06-01 stars:>500", 10),
    (DIR_05, "temporal knowledge graph OR fact checking rag stars:>300", 8),
    (DIR_06, "obsidian timeline OR rag OR sync plugin stars:>300", 10),
    (DIR_09, "awesome osint OR awesome rss OR awesome obsidian stars:>500", 10),
    (DIR_09, "awesome whisper OR awesome rag OR awesome scraping stars:>300", 10),
    (DIR_09, "awesome feishu OR awesome lark OR awesome n8n stars:>50", 8),
]

AWESOME_RECURSIVE_SOURCES = [
    ("jivoi/awesome-osint", DIR_03, 10),
    ("AboutRSS/ALL-about-RSS", DIR_04, 10),
]


def run_gh(args: list[str], timeout: int = 30) -> tuple[int, str, str]:
    proc = subprocess.run(
        [str(GH_CMD), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    return proc.returncode, proc.stdout, proc.stderr


def discover_via_search() -> list[tuple[str, str, str]]:
    discovered: list[tuple[str, str, str]] = []
    for direction, query, limit in SEARCH_QUERIES:
        rc, out, err = run_gh(
            [
                "search",
                "repos",
                query,
                "--sort",
                "stars",
                "--limit",
                str(limit),
                "--json",
                "fullName,stargazersCount,isArchived",
            ],
            timeout=30,
        )
        if rc != 0:
            print(f"[WARN] Search failed for ({query}): {err.strip()[:120]}")
            continue
        try:
            items = json.loads(out)
        except json.JSONDecodeError:
            continue
        for it in items:
            fn = it.get("fullName")
            if fn and not it.get("isArchived"):
                discovered.append((direction, fn, f"search:{query[:35]}"))
        time.sleep(0.4)
    print(f"[OK] Live gh search discovered {len(discovered)} candidate hits")
    return discovered


def discover_from_awesome_readmes() -> list[tuple[str, str, str]]:
    discovered: list[tuple[str, str, str]] = []
    gh_link_re = re.compile(r"https?://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)")
    skip_owners = {"topics", "search", "trending", "features", "marketplace", "orgs", "sponsors", "login"}
    for repo_name, default_dir, cap in AWESOME_RECURSIVE_SOURCES:
        rc, out, err = run_gh(["api", f"repos/{repo_name}/readme"], timeout=25)
        if rc != 0:
            print(f"[WARN] Could not fetch README for {repo_name}: {err.strip()[:100]}")
            continue
        try:
            data = json.loads(out)
            content = base64.b64decode(data.get("content", "")).decode("utf-8", errors="ignore")
        except Exception:
            continue
        seen_local = set()
        for m in gh_link_re.finditer(content):
            slug = m.group(1).rstrip(".)],;").replace(".git", "")
            parts = slug.split("/")
            if len(parts) != 2:
                continue
            owner, repo = parts
            if owner.lower() in skip_owners or "#" in repo or "?" in repo:
                continue
            low = slug.lower()
            if low == repo_name.lower() or low in seen_local:
                continue
            seen_local.add(low)
            discovered.append((default_dir, slug, f"awesome:{repo_name}"))
            if len(seen_local) >= cap:
                break
    print(f"[OK] Recursive Awesome README mining extracted {len(discovered)} candidate repos")
    return discovered


def fetch_repo_exact(slug: str) -> tuple[str, dict | None, str | None]:
    rc, out, err = run_gh(["api", f"repos/{slug}"], timeout=25)
    if rc != 0:
        return slug, None, err.strip()[:180]
    try:
        raw = json.loads(out)
    except json.JSONDecodeError as exc:
        return slug, None, f"json_error: {exc}"
    if "full_name" not in raw:
        return slug, None, f"missing full_name: {str(raw)[:120]}"

    lic = raw.get("license") or {}
    pushed_raw = raw.get("pushed_at") or ""
    pushed_date = pushed_raw[:10] if len(pushed_raw) >= 10 else ""
    record = {
        "queried_slug": slug,
        "full_name": raw["full_name"],
        "html_url": raw.get("html_url", f"https://github.com/{raw['full_name']}"),
        "description": (raw.get("description") or "").strip(),
        "stars": int(raw.get("stargazers_count", 0)),
        "forks": int(raw.get("forks_count", 0)),
        "watchers": int(raw.get("subscribers_count", 0)),  # TRUE Watchers!
        "api_watchers_count_trap": int(raw.get("watchers_count", 0)),  # Stored only for audit comparison
        "open_issues": int(raw.get("open_issues_count", 0)),
        "pushed_at": pushed_date,
        "pushed_at_iso": pushed_raw,
        "created_at": (raw.get("created_at") or "")[:10],
        "archived": bool(raw.get("archived", False)),
        "disabled": bool(raw.get("disabled", False)),
        "language": raw.get("language") or "Markdown/Docs",
        "license": lic.get("spdx_id") or lic.get("name") or "未声明/自定义",
        "topics": raw.get("topics") or [],
        "default_branch": raw.get("default_branch") or "main",
        "homepage": (raw.get("homepage") or "").strip(),
        "verified_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    return slug, record, None


def main() -> None:
    parser = argparse.ArgumentParser(description="Mine and API-verify GitHub repositories")
    parser.add_argument("--refresh", action="store_true", help="Ignore existing cache and re-verify all repos")
    args = parser.parse_args()

    ROOT.mkdir(parents=True, exist_ok=True)
    (ROOT / "data").mkdir(parents=True, exist_ok=True)

    # 1. Load cache if present
    cache: dict[str, dict] = {}
    if CACHE_PATH.exists() and not args.refresh:
        try:
            cache = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
            print(f"[OK] Loaded {len(cache)} cached API records")
        except Exception:
            cache = {}

    # 2. Assemble candidate pool (seed + live search + awesome recursive)
    candidate_map: dict[str, dict] = {}
    for direction, repos in SEED_REPOS.items():
        for slug in repos:
            key = slug.strip().lower()
            if key not in candidate_map:
                candidate_map[key] = {"slug": slug.strip(), "direction": direction, "origin": "seed"}

    for direction, slug, origin in discover_via_search():
        key = slug.strip().lower()
        if key not in candidate_map:
            candidate_map[key] = {"slug": slug.strip(), "direction": direction, "origin": origin}

    for direction, slug, origin in discover_from_awesome_readmes():
        key = slug.strip().lower()
        if key not in candidate_map:
            candidate_map[key] = {"slug": slug.strip(), "direction": direction, "origin": origin}

    print(f"[INFO] Total deduplicated candidates to verify: {len(candidate_map)}")

    # 3. Verify every candidate via GET /repos/{owner}/{repo}
    to_fetch = [meta["slug"] for key, meta in candidate_map.items() if key not in cache]
    print(f"[INFO] Fetching {len(to_fetch)} uncached repos via gh.cmd api repos/{{owner}}/{{repo}}...")

    failed: list[dict] = []
    if to_fetch:
        with ThreadPoolExecutor(max_workers=8) as pool:
            futs = {pool.submit(fetch_repo_exact, slug): slug for slug in to_fetch}
            done_cnt = 0
            for fut in as_completed(futs):
                slug, rec, err = fut.result()
                done_cnt += 1
                if rec:
                    cache[slug.lower()] = rec
                    cache[rec["full_name"].lower()] = rec
                else:
                    failed.append({"slug": slug, "error": err})
                if done_cnt % 25 == 0 or done_cnt == len(to_fetch):
                    print(f"  -> Verified {done_cnt}/{len(to_fetch)} (failed so far: {len(failed)})")

    CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")

    # 4. Deduplicate by canonical full_name (resolves redirects/renames)
    verified_by_canonical: dict[str, dict] = {}
    for key, meta in candidate_map.items():
        rec = cache.get(key)
        if not rec or rec.get("disabled"):
            continue
        canon = rec["full_name"].lower()
        if canon not in verified_by_canonical:
            merged = dict(rec)
            merged["direction"] = meta["direction"]
            merged["origin"] = meta["origin"]
            verified_by_canonical[canon] = merged
        else:
            # Prefer seed direction classification if duplicate discovered via search
            if meta["origin"] == "seed":
                verified_by_canonical[canon]["direction"] = meta["direction"]
                verified_by_canonical[canon]["origin"] = "seed"

    # Sort all verified repos by direction then stars desc
    verified_list = sorted(
        verified_by_canonical.values(),
        key=lambda x: (x["direction"], -x["stars"]),
    )

    # Count per direction
    by_dir: dict[str, int] = {}
    for r in verified_list:
        by_dir[r["direction"]] = by_dir.get(r["direction"], 0) + 1

    output = {
        "verified_at_local": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "verified_date": datetime.now().strftime("%Y-%m-%d"),
        "total_candidates": len(candidate_map),
        "total_verified": len(verified_list),
        "total_failed": len(failed),
        "counts_by_direction": by_dir,
        "repos": verified_list,
        "failed": failed,
    }
    OUT_PATH.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== VERIFICATION SUMMARY ===")
    print(f"Total candidates: {len(candidate_map)}")
    print(f"Total verified  : {len(verified_list)}")
    print(f"Total failed    : {len(failed)}")
    for d, c in sorted(by_dir.items()):
        print(f"  {d}: {c}")
    # Sanity check subscribers_count != stargazers_count on top repos
    sample_diff = sum(1 for r in verified_list if r["stars"] >= 50 and r["watchers"] != r["stars"])
    sample_ge50 = sum(1 for r in verified_list if r["stars"] >= 50)
    print(f"Watchers (subscribers_count) != Stars on repos with >=50 stars: {sample_diff}/{sample_ge50}")


if __name__ == "__main__":
    main()
