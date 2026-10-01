# AudioSRT

<img src="./logo.png" alt="AudioSRT" width="64" style="border-radius: 50%; display: block; margin: 0 auto; border: 2px solid #ccc;">

Accurate, well-timed SRT subtitles from any audio file — **100% local**, your audio never leaves your device. Built for dropping straight into DaVinci Resolve.

![License](https://img.shields.io/badge/license-MIT-green)

## Requirements

- **macOS on Apple Silicon** (M1–M4). Transcription runs on the Apple GPU via [MLX](https://github.com/ml-explore/mlx).
- Python 3.10+

## Quick Start

```bash
# Setup
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Convert one file (writes your_audio.srt next to it)
python3 audio_to_srt.py your_audio.wav

# Pick a model, or set the output path
python3 audio_to_srt.py your_audio.mp3 -m large -o subs.srt
```

The first run downloads the model (cached afterwards). Supported audio: `wav`, `mp3`, `m4a`, `flac`, and more.

## Models

One `--model` flag chooses the transcription engine:

| `--model`  | Engine                     | Best for | Speed (M-series) |
|------------|----------------------------|----------|------------------|
| `turbo` *(default)* | Whisper large-v3-turbo | Most content, incl. technical / acronym-heavy speech (REST, HTTP, API). Formats numbers as digits. | ~3× realtime |
| `large`    | Whisper large-v3           | Highest accuracy, trickier audio | slower |
| `parakeet` | NVIDIA Parakeet TDT 0.6b v3 | Fastest turnaround; great on plain English, but can mishear uncommon acronyms | ~10×+ realtime |

You can also pass a full Hugging Face model id (e.g. `-m mlx-community/whisper-medium`).

> **Why turbo is the default:** On a benchmark of acronym-heavy tutorial audio, Whisper transcribed "REST APIs" and "year 2000" correctly while Parakeet heard "arrest APIs" and "two thousand". For most spoken-word content the engines are very close; switch to `parakeet` when speed matters more than the occasional acronym.

## Names & jargon (`--prompt`)

Speech models mishear newer brand names and domain terms — e.g. "ChatGPT" → "chargeGPT", "Claude" → "cloud", "GPU" → "GBU". Pass the terms (and proper names) you expect via `--prompt` to bias the transcription. It fixes them at the source:

```bash
python3 audio_to_srt.py talk.wav \
  --prompt "ChatGPT, Claude, GPU, transformer, scaled dot-product attention, Harsh"
```

Just listing the words is enough. `--prompt` applies to the Whisper models (`turbo`, `large`); it is ignored by `parakeet`.

## Subtitle quality

Subtitles are built from **word-level timestamps**, not just coarse segments, so cues land on the right moment. The segmenter:

- breaks at sentence ends and natural pauses,
- balances each cue into at most two lines (≤42 chars/line by default),
- keeps cues on screen long enough to read, and
- never overlaps the next cue.

Tune the layout:

```bash
python3 audio_to_srt.py your_audio.wav --max-chars 38 --max-duration 5
```

## Batch conversion

Convert every audio file in a folder, loading the model once:

```bash
python3 batch_convert.py ./recordings -o ./subtitles -m turbo
```

## Use in DaVinci Resolve

1. Import your video file.
2. Right-click the video in the Media Pool → **Import Subtitle**.
3. Choose the generated `.srt` — it syncs automatically.

## Privacy

- **No cloud uploads** — everything runs locally
- **No tracking** — zero analytics or telemetry
- **No accounts** — no sign-up required
- **Open source** — fully auditable

## License

MIT — use freely.
