# -*- coding: utf-8 -*-
"""
跨机环境一键体检器 (check_machine_env.py)
用于新电脑（尤其是 NVIDIA 独显台式机）接管本专项文件夹后，3 秒核验：
1. 当前工作目录定位与 Git 远端状态；
2. uv / Python / Git / Node / gh / lark-cli 可用性与登录状态；
3. 显卡算力自动探测（识别 NVIDIA 独显台式机 vs 核显轻薄本，给出对应运行模式）；
4. Obsidian Vault 注册状态检查（并支持 --register-obsidian 一键绑定当前目录）；
5. 自动化门禁 scripts/lint_vault.py --strict 校验状态。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def find_gh() -> str | None:
    if shutil.which("gh"):
        return shutil.which("gh")
    cand = Path.home() / ".gemini" / "config" / "plugins" / "github" / "skills" / "github" / "scripts" / "gh.cmd"
    return str(cand) if cand.exists() else None


def find_lark_run_js() -> Path | None:
    env_p = os.environ.get("LARK_CLI_RUN_JS")
    if env_p and Path(env_p).exists():
        return Path(env_p)
    candidates = [
        Path(os.environ.get("APPDATA", "")) / "npm" / "node_modules" / "@larksuite" / "cli" / "scripts" / "run.js",
        Path.home() / "AppData" / "Roaming" / "npm" / "node_modules" / "@larksuite" / "cli" / "scripts" / "run.js",
    ]
    for c in candidates:
        if c.exists():
            return c
    return None


def run_cmd(cmd: list[str], timeout: int = 15) -> tuple[int, str]:
    try:
        p = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
        return p.returncode, (p.stdout + "\n" + p.stderr).strip()
    except Exception as e:
        return -1, str(e)


def check_obsidian(register: bool) -> str:
    appdata = os.environ.get("APPDATA")
    if not appdata:
        return "非 Windows 环境或未检测到 APPDATA"
    cfg_path = Path(appdata) / "obsidian" / "obsidian.json"
    if not cfg_path.exists():
        return f"未找到 {cfg_path}（请先安装并打开一次 Obsidian）"
    data = json.loads(cfg_path.read_text(encoding="utf-8"))
    vaults = data.setdefault("vaults", {})
    root_norm = str(ROOT.resolve()).lower()
    for vid, v in vaults.items():
        if str(Path(v.get("path", "")).resolve()).lower() == root_norm:
            return f"已注册 Vault (id={vid}) -> {v.get('path')}"
    if register:
        vid = hashlib.md5(root_norm.encode("utf-8")).hexdigest()[:16]
        vaults[vid] = {"path": str(ROOT.resolve()), "ts": int(time.time() * 1000)}
        cfg_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return f"已自动注册当前目录为 Obsidian Vault (id={vid}) -> {ROOT.resolve()}"
    return f"尚未注册当前目录到 Obsidian（可运行 --register-obsidian 一键绑定）"


def main() -> None:
    parser = argparse.ArgumentParser(description="Elon Musk OSINT Vault 跨机环境体检器")
    parser.add_argument("--register-obsidian", action="store_true", help="将当前目录一键注册进本机 Obsidian Vault 列表")
    args = parser.parse_args()

    print("============================================================")
    print("  埃隆·马斯克 (Elon Musk) 情报中枢 — 跨机环境一键体检报告")
    print("============================================================")
    print(f"[DIR]  当前专项目录 : {ROOT}")
    print(f"[SKILL] 项目内置技能: {'.agents/skills/elon-musk-osint-vault/SKILL.md -> 存在' if (ROOT / '.agents/skills/elon-musk-osint-vault/SKILL.md').exists() else '缺失'}")
    print(f"[RULES] 治理内核规则: {'AGENTS.md -> 存在' if (ROOT / 'AGENTS.md').exists() else '缺失'}")

    # Core CLIs
    for tool in ("uv", "git", "node"):
        path = shutil.which(tool)
        if path:
            rc, out = run_cmd([path, "--version"])
            ver = out.splitlines()[0] if out else "ok"
            print(f"[OK]   {tool:8s}     : {ver}")
        else:
            print(f"[MISS] {tool:8s}     : 未安装或未加入 PATH")

    # GitHub CLI & Auth
    gh = find_gh()
    if gh:
        rc, out = run_cmd([gh, "auth", "status"])
        status = "已登录" if rc == 0 else "未登录（请执行 gh auth login）"
        print(f"[{'OK' if rc == 0 else 'WARN'}]   gh CLI       : {status}")
    else:
        print("[MISS] gh CLI       : 未找到（请安装 GitHub CLI 或启用 Antigravity GitHub 插件）")

    # Feishu lark-cli
    lark_js = find_lark_run_js()
    if lark_js:
        rc, out = run_cmd(["node", str(lark_js), "auth", "status"])
        status = "已就绪" if rc == 0 else "已安装但待授权（请执行 lark-cli auth login）"
        print(f"[{'OK' if rc == 0 else 'WARN'}]   lark-cli     : {status} ({lark_js})")
    else:
        print("[MISS] lark-cli     : 未安装（请执行 npm i -g @larksuite/cli 后登录）")

    # GPU Detection
    nvsmi = shutil.which("nvidia-smi")
    if nvsmi:
        rc, out = run_cmd([nvsmi, "--query-gpu=name,memory.total", "--format=csv,noheader"])
        if rc == 0 and out:
            print(f"[GPU]  检测到 NVIDIA 独显: {out.splitlines()[0]} -> 解锁满血 WhisperX 播客说话人分离模式！")
        else:
            print("[GPU]  未检测到可用 NVIDIA GPU -> 启用轻量 CPU / 云 API 采集同步模式")
    else:
        print("[GPU]  未检测到 nvidia-smi -> 轻量核显/轻薄本模式（采集/门禁/飞书/Git 全流程零压力）")

    # Obsidian
    print(f"[OBSIDIAN]          : {check_obsidian(args.register_obsidian)}")

    # Git Remote
    rc, branch = run_cmd(["git", "rev-parse", "--abbrev-ref", "HEAD"])
    rc2, ssl = run_cmd(["git", "config", "--get", "http.sslBackend"])
    print(f"[GIT]  分支={branch.strip() if rc == 0 else '未知'} | sslBackend={ssl.strip() if rc2 == 0 else '默认'}")

    # Lint Gate
    rc_lint, out_lint = run_cmd(["uv", "run", "--python", "3.12", "python", str(ROOT / "scripts" / "lint_vault.py"), "--strict"], timeout=30)
    print(f"[LINT] 门禁校验     : {'PASS (0 ERROR)' if rc_lint == 0 else 'FAIL — 请运行 lint_vault.py 排查'}")
    print("============================================================")


if __name__ == "__main__":
    main()
