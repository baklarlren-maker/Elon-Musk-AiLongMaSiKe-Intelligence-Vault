# 飞书 CLI 实操避坑、端点架构与 GitHub 运维手册

## 一、飞书端点台账（SSOT 位于 `data/feishu_endpoints.json`）

不要在脚本中写死飞书节点 ID，一律从 `data/feishu_endpoints.json` 动态读取：
- **知识库空间**：`space_id`（`homepage_node` 对应总控首页）
- **四表多维表格中枢**：`base_token`
  - `table_ids.daily_intel`：`每日高信号情报流`（含 `必读星级`、`处理状态` 单选字段）
  - `table_ids.claim_tracker`：`预测与承诺追溯账本 (Claim Tracker)`
  - `table_ids.source_map`：`全渠道高价值信源地图`
  - `table_ids.quotes_bank`：`经典金句与第一性原理库`
- **专属情报群**：`chat_id`（使用 `--as bot` 发群早报；知识库与多维表格操作使用 `--as user`）

## 二、Windows 下调用 `lark-cli` 的 5 个关键避坑规则

1. **绕过 PowerShell ExecutionPolicy 与 `cmd.exe` 的 `&` 截断**：
   - 在 Python 脚本中不要调裸 `lark-cli`，通过 `_resolve_lark_run_js()` 定位 `%APPDATA%\npm\node_modules\@larksuite\cli\scripts\run.js`，直接 `subprocess.run(["node", str(NODE_RUN_JS), ...], cwd=str(ROOT))`。
   - 新电脑安装飞书 CLI 命令：`npm install -g @larksuite/cli`，然后执行用户授权登录：`& "$env:APPDATA\npm\lark-cli.cmd" auth login`（需覆盖 `wiki` / `docx` / `base` / `drive` / `offline_access`）。
2. **`@file` 相对路径约束**：`docs +update --content`、`base +record-batch-create --json` 传入文件时，必须在 `cwd=ROOT` 下传相对路径如 `@./data/_tmp.json`，操作完立即删除临时文件。
3. **Bitable `select` 字段写入格式**：无论单选（`multiple: false`）还是多选，写入 CellValue 时**一律传字符串列表**（如 `"必读星级": ["⭐⭐⭐⭐⭐ 必读基石"]`），传裸字符串会报类型错误。
4. **`base +record-list` 产物清理**：该命令返回 manifest JSON 并在当前目录生成 `tbl*.ndjson` 和 `tbl*.manifest.json` 文件，读取完毕后务必立即 `unlink()` 清理，避免污染 Git 工作区。
5. **批量删除需 `--yes`**：`base +record-delete` 属高风险写操作，仅在用户明确要求清洗数据时携带 `--yes` 执行。

## 三、GitHub 运维与防错

- **公开仓仓库地址**：`https://github.com/baklarlren-maker/Elon-Musk-AiLongMaSiKe-Intelligence-Vault`
- **云端自动调度**：`.github/workflows/daily_musk_osint.yml`（每天北京时间 08:30 自动执行 V2 采集 → `lint_vault.py --strict` → 若配置 `FEISHU_WEBHOOK_URL` 则推送群早报 → `git push`）。
- **Windows 代理 SSL 报错修复**：若 `git push` 遇到 `schannel: SEC_E_UNTRUSTED_ROOT`，只需在仓库目录执行一次：
  ```powershell
  git config http.sslBackend openssl
  ```
- **可视化海报重渲染**：修改横幅文案或布局后运行：
  ```powershell
  uv run --python 3.12 --with pillow python scripts/generate_visual_assets.py
  ```
