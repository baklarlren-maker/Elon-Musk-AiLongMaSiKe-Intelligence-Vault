# 台式机 NVIDIA GPU 长播客说话人分离与双机协同 SOP

> **双机算力分工定位**：
> - **轻薄本（Intel Arc 2G 核显）**：日常轻量采集、SEC XML 解码、Obsidian 阅读双链、飞书同步、Excel 宝典维护。
> - **台式机（NVIDIA 独立显卡，建议 ≥ 8GB VRAM）**：除支持轻薄本全部日常功能外，**额外解锁本地满血 WhisperX `large-v3` (CUDA) + `pyannote/speaker-diarization-3.1` 说话人分离**，将 2~3 小时马斯克深度长播客精准切分为 `[HH:MM:SS] [SPEAKER_XX]` 双语带时间戳原件！

---

## 一、台式机首次前置准备（仅做 1 次）

1. 确认显卡驱动与 CUDA 可用：`nvidia-smi` 能正常显示 GPU 型号与显存。
2. 准备免费 HuggingFace 只读 Token（用于下载 `pyannote/speaker-diarization-3.1`）：
   - 在 HuggingFace 官网同意 `pyannote/speaker-diarization-3.1` 与 `pyannote/segmentation-3.0` 协议；
   - 在本目录 `.env` 文件中写入 `HF_TOKEN=hf_你的只读token`（`.env` 已被 `.gitignore` 忽略，绝不提交 Git！）。
3. 确认本机已安装 `ffmpeg`（供 `yt-dlp` 抽音频，Windows 可通过 `winget install Gyan.FFmpeg` 安装）。

---

## 二、一键运行长播客转写与说话人分离

```powershell
# 示例：转写马斯克 173 分钟 Moonshots 深度播客
uv run --python 3.12 --with yt-dlp --with whisperx python scripts/gpu_worker_whisperx_diarize.py `
  --url "https://www.youtube.com/watch?v=RSNuB9pj9P8" `
  --title "2026-01_Moonshots_173min_ElonMusk"
```

---

## 三、严格遵守 Raw → Wiki 二次提炼纪律（绝不直塞万字原件）

1. **原始完整逐字稿落点**：务必保存在 **`raw/transcripts/YYYY-MM/<标题>_原始逐字稿.md`**（仅作为只读证据锚，绝不直接放进 `wiki/` 或推给飞书群！）。
   *(注：如旧版 `gpu_worker_whisperx_diarize.py` 默认写入目录需调整，请确认其 `TRANSCRIPT_DIR = ROOT / "raw" / "transcripts"`。)*
2. **高密度精读提炼**：由台式机 Antigravity 通读逐字稿，产出：
   - 1 篇结构化精读卡写入 `wiki/analyses/`（含 7 字段 YAML、`source_raw` 指向逐字稿、核心观点/物理逻辑/商业决策/关键时间承诺）；
   - 将访谈中马斯克给出的新时间表或预测变更追加到 `wiki/claims/埃隆马斯克预测与承诺追溯总表.md` 与飞书多维表格 `预测与承诺追溯账本`；
   - 精选 3~5 句原话金句入 `wiki/analyses/马斯克经典金句分类总库_创业_物理_工程_未来.md`；
3. **过门禁并回流轻薄本**：
   ```powershell
   uv run --python 3.12 python scripts/lint_vault.py --strict
   git add -A
   git commit -m "feat(transcript): add distilled notes & claims from podcast"
   git push origin main
   ```
   轻薄本只需 `git pull --rebase`（或双击 `run_daily_sync.bat`），Obsidian 零延迟同步全部成果！
