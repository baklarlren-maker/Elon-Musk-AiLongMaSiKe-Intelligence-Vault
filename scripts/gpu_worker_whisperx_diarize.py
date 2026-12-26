# -*- coding: utf-8 -*-
"""
【高配 NVIDIA 独显台式机专属重算力节点脚本】
用途：将任意埃隆·马斯克长播客 / YouTube 访谈 / 特斯拉季度财报电话会音视频，
自动执行：yt-dlp 音频抽取 → WhisperX large-v3 (CUDA) 词级对齐转写 → pyannote/speaker-diarization-3.1 说话人分离
→ 输出带 [HH:MM:SS] [SPEAKER_XX] 精确时间戳的 Obsidian Markdown 逐字稿 → 可选自动 git commit & push 回流轻薄本与飞书！

硬件提示：
- 强烈建议在你的 NVIDIA 独立显卡台式机上运行（推荐 ≥ 8GB VRAM）。
- 首次运行需设置环境变量 HF_TOKEN（HuggingFace 免费读取 Token，并在 HF 官网同意 pyannote/speaker-diarization-3.1 协议）。

使用示例（在台式机 git clone 本库后执行）：
  uv run --python 3.12 --with yt-dlp --with whisperx python scripts/gpu_worker_whisperx_diarize.py --url "https://www.youtube.com/watch?v=RSNuB9pj9P8" --title "2026-01_Moonshots_173分钟深度播客" --git-push
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TRANSCRIPT_DIR = ROOT / "raw" / "transcripts"
MEDIA_CACHE_DIR = ROOT / "data" / "media_cache"


def fmt_ts(seconds: float) -> str:
    sec = int(max(0, seconds))
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def download_audio(url: str, stem: str) -> Path:
    MEDIA_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    out_tpl = str(MEDIA_CACHE_DIR / f"{stem}.%(ext)s")
    cmd = [
        sys.executable, "-m", "yt_dlp",
        "-x", "--audio-format", "mp3",
        "--audio-quality", "0",
        "-o", out_tpl,
        url,
    ]
    print(f"[STEP 1/3] Downloading audio via yt-dlp: {url}")
    subprocess.run(cmd, check=True)
    matches = sorted(MEDIA_CACHE_DIR.glob(f"{stem}.*"))
    if not matches:
        raise FileNotFoundError(f"Audio file not found for stem {stem}")
    return matches[0]


def run_whisperx_diarization(audio_path: Path, model_name: str, language: str | None) -> list[dict]:
    import torch
    import whisperx

    device = "cuda" if torch.cuda.is_available() else "cpu"
    compute_type = "float16" if device == "cuda" else "int8"
    print(f"[STEP 2/3] Running WhisperX ({model_name}) on {device} ({compute_type})...")
    if device != "cuda":
        print("[WARN] 未检测到 NVIDIA CUDA GPU，已降级为 CPU int8 模式（长音频将较慢）。")

    model = whisperx.load_model(model_name, device, compute_type=compute_type, language=language)
    audio = whisperx.load_audio(str(audio_path))
    result = model.transcribe(audio, batch_size=16 if device == "cuda" else 4)
    detected_lang = result.get("language", language or "en")

    # 词级时间戳强对齐
    align_model, metadata = whisperx.load_align_model(language_code=detected_lang, device=device)
    result = whisperx.align(result["segments"], align_model, metadata, audio, device, return_char_alignments=False)

    # 说话人分离 (Speaker Diarization)
    hf_token = os.environ.get("HF_TOKEN", "").strip()
    if hf_token:
        print("[STEP 2.5/3] Running pyannote speaker diarization (区分主持人与马斯克原声)...")
        diarize_model = whisperx.DiarizationPipeline(use_auth_token=hf_token, device=device)
        diarize_segments = diarize_model(audio)
        result = whisperx.assign_word_speakers(diarize_segments, result)
    else:
        print("[WARN] 未设置 HF_TOKEN，跳过 Pyannote 说话人分离（仍保留高精度词级时间戳）。")

    return result.get("segments", [])


def write_transcript_markdown(title: str, source_url: str, segments: list[dict]) -> Path:
    TRANSCRIPT_DIR.mkdir(parents=True, exist_ok=True)
    safe_title = "".join(c if c not in '<>:"/\\|?*' else "_" for c in title).strip()
    out_md = TRANSCRIPT_DIR / f"{safe_title}_说话人分离逐字稿.md"
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    speakers = sorted({s.get("speaker", "SPEAKER_UNKNOWN") for s in segments})
    lines = [
        "---",
        f'title: "{title}（说话人分离逐字稿）"',
        f'source_url: "{source_url}"',
        f'transcribed_at: "{now_str}"',
        f"segments_count: {len(segments)}",
        f"speakers_detected: {speakers}",
        "tags:",
        "  - elon-musk",
        "  - podcast-transcript",
        "  - speaker-diarization",
        "---",
        "",
        f"# {title} — 说话人分离带时间戳逐字稿",
        "",
        f"> **原视频/音频入口**：{source_url}",
        f"> **识别说话人列表**：`{', '.join(speakers)}`（可在阅读核对后批量将对应 `SPEAKER_XX` 替换为 `Elon Musk` 与主持人姓名）",
        "",
        "## 带时间戳逐字实录",
        "",
    ]

    last_speaker = None
    for seg in segments:
        spk = seg.get("speaker", "SPEAKER_00")
        ts = fmt_ts(seg.get("start", 0.0))
        txt = (seg.get("text") or "").strip()
        if not txt:
            continue
        if spk != last_speaker:
            lines.append(f"\n### [{ts}] {spk}")
            last_speaker = spk
        lines.append(f"- `{ts}` {txt}")

    out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[STEP 3/3] Saved transcript to: {out_md}")
    return out_md


def main() -> None:
    parser = argparse.ArgumentParser(description="NVIDIA GPU WhisperX + Pyannote Speaker Diarization Worker")
    parser.add_argument("--url", help="YouTube / X / Podcast URL to download and transcribe")
    parser.add_argument("--audio", help="Local audio/video file path")
    parser.add_argument("--title", required=True, help="Output Markdown title, e.g. 2026-01_Moonshots_173min")
    parser.add_argument("--model", default="large-v3", help="Whisper model size (default: large-v3)")
    parser.add_argument("--lang", default="en", help="Language code (default: en)")
    parser.add_argument("--git-push", action="store_true", help="Auto git add/commit/push transcript back to GitHub")
    args = parser.parse_args()

    if not args.url and not args.audio:
        parser.error("必须提供 --url 或 --audio 参数之一。")

    audio_path = Path(args.audio) if args.audio else download_audio(args.url, args.title)
    segments = run_whisperx_diarization(audio_path, args.model, args.lang)
    out_md = write_transcript_markdown(args.title, args.url or str(audio_path), segments)

    if args.git_push:
        subprocess.run(["git", "-C", str(ROOT), "add", str(out_md.relative_to(ROOT))], check=True)
        subprocess.run(["git", "-C", str(ROOT), "commit", "-m", f"transcript: add {args.title}"], check=True)
        subprocess.run(["git", "-C", str(ROOT), "push"], check=True)
        print("[OK] Pushed diarized transcript to GitHub -> laptop Obsidian will auto-pull!")


if __name__ == "__main__":
    main()
