#!/usr/bin/env python3
"""
Audio to SRT Converter
Converts audio files to accurate, well-timed SRT subtitles, ready to import into
DaVinci Resolve. Runs 100% locally on Apple Silicon via MLX.

Two transcription engines are supported behind a single --model flag:

  turbo     Whisper large-v3-turbo  (default) -- most accurate on technical /
            acronym-heavy speech (REST, HTTP, API), formats numbers as digits.
  large     Whisper large-v3                  -- highest accuracy, a bit slower.
  parakeet  NVIDIA Parakeet TDT 0.6b v3       -- fastest (many times realtime on
            an M-series chip); slightly lower avg WER on plain English but can
            mishear uncommon acronyms.

Both engines emit word-level timestamps, which this tool turns into cleanly
segmented two-line cues that break at sentence and pause boundaries.
"""

import argparse
import math
import sys
from datetime import timedelta
from pathlib import Path

import srt

# model alias -> (engine, Hugging Face id)
MODELS = {
    "turbo": ("whisper", "mlx-community/whisper-large-v3-turbo"),
    "large": ("whisper", "mlx-community/whisper-large-v3-mlx"),
    "parakeet": ("parakeet", "mlx-community/parakeet-tdt-0.6b-v3"),
}
DEFAULT_MODEL = "turbo"

# Subtitle layout (broadly aligned with professional subtitle guidelines).
DEFAULT_MAX_LINE_CHARS = 42   # characters per line; cues wrap into at most 2 lines
DEFAULT_MAX_DURATION = 6.0    # seconds a single cue may stay on screen
MAX_LINES = 2
MIN_DURATION = 1.2            # short cues are extended up to this (never over the next cue)
PHRASE_GAP = 0.8             # a silence longer than this forces a cue break

# Parakeet: transcribe long audio in overlapping chunks to bound memory.
CHUNK_DURATION = 120.0
CHUNK_OVERLAP = 15.0

SENTENCE_ENDINGS = (".", "!", "?", "…")
# Abbreviations whose trailing period must not be treated as a sentence end.
ABBREVIATIONS = {
    "dr.", "mr.", "mrs.", "ms.", "prof.", "sr.", "jr.", "st.", "vs.",
    "etc.", "e.g.", "i.e.", "no.", "fig.", "inc.", "ltd.", "co.",
}


def resolve_model(name: str):
    """Map a model alias to (engine, hf_id); a full HF id passes through."""
    if name in MODELS:
        return MODELS[name]
    engine = "parakeet" if "parakeet" in name.lower() else "whisper"
    return engine, name


# ---------------------------------------------------------------------------- #
# Engines: each returns a flat list of words -> [{"text", "start", "end"}, ...]
# ---------------------------------------------------------------------------- #
class WhisperEngine:
    def __init__(self, model_id: str):
        import mlx_whisper  # lazy: only needed when this engine is selected

        self._mlx_whisper = mlx_whisper
        self.model_id = model_id

    def transcribe_words(self, audio_path: str, prompt: str = None):
        # initial_prompt biases decoding toward domain terms / proper nouns
        # (e.g. "ChatGPT, Claude, GPU") that the model would otherwise mishear.
        result = self._mlx_whisper.transcribe(
            audio_path,
            path_or_hf_repo=self.model_id,
            word_timestamps=True,
            initial_prompt=prompt or None,
            verbose=False,  # False (not None) shows a tqdm progress bar
        )
        words = []
        for segment in result["segments"]:
            for w in segment.get("words", []):
                raw = w["word"]
                text = raw.strip()
                if text:
                    # Whisper splits "multi-head" / "100,000" / "2.5" into pieces like
                    # "-head", ",000", ".5" with no leading space; mark them so they
                    # are re-attached to the previous word instead of spaced apart.
                    glue = not raw.startswith(" ") and not text[0].isalnum()
                    words.append(
                        {"text": text, "start": float(w["start"]), "end": float(w["end"]),
                         "glue": glue}
                    )
        return words


class ParakeetEngine:
    def __init__(self, model_id: str):
        from parakeet_mlx import from_pretrained  # lazy

        self.model = from_pretrained(model_id)

    def transcribe_words(self, audio_path: str, prompt: str = None):
        # Parakeet has no prompt-conditioning; the argument is accepted for a
        # uniform engine interface but ignored.
        if prompt:
            print("Note: --prompt is ignored by the parakeet engine.")
        result = self.model.transcribe(
            audio_path,
            chunk_duration=CHUNK_DURATION,
            overlap_duration=CHUNK_OVERLAP,
        )
        tokens = [tk for sentence in result.sentences for tk in sentence.tokens]
        return self._words_from_tokens(tokens)

    @staticmethod
    def _words_from_tokens(tokens):
        """Reconstruct words from sub-word tokens.

        A new word starts whenever a token's text begins with a space; trailing
        punctuation tokens (no leading space) attach to the current word.
        """
        words = []
        for tk in tokens:
            if not words or tk.text.startswith(" "):
                words.append({"text": tk.text, "start": tk.start, "end": tk.end})
            else:
                words[-1]["text"] += tk.text
                words[-1]["end"] = tk.end
        out = []
        for w in words:
            text = w["text"].strip()
            if text:
                out.append({"text": text, "start": w["start"], "end": w["end"]})
        return out


def build_engine(model_size: str):
    engine_name, model_id = resolve_model(model_size)
    print(f"Engine: {engine_name}  |  model: {model_id}")
    print("(first run downloads the model; later runs load from cache)")
    return (ParakeetEngine if engine_name == "parakeet" else WhisperEngine)(model_id)


class AudioToSRT:
    def __init__(self, model_size: str = DEFAULT_MODEL):
        """Load a transcription engine for the given model alias or HF id."""
        self.engine = build_engine(model_size)
        print("Model loaded successfully!")

    def transcribe_to_srt(
        self,
        audio_path,
        output_path=None,
        max_chars_per_line: int = DEFAULT_MAX_LINE_CHARS,
        max_duration: float = DEFAULT_MAX_DURATION,
        prompt: str = None,
    ) -> str:
        """Transcribe an audio file and write an SRT next to it (or to output_path)."""
        audio_path = Path(audio_path)
        if not audio_path.exists():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        if output_path is None:
            output_path = audio_path.with_suffix(".srt")
        output_path = Path(output_path)

        print(f"Transcribing: {audio_path}")
        words = self.engine.transcribe_words(str(audio_path), prompt=prompt)

        print("Transcription complete! Building subtitles...")
        subtitles = self._build_subtitles(words, max_chars_per_line, max_duration)

        output_path.write_text(srt.compose(subtitles), encoding="utf-8")
        print(f"SRT file created: {output_path} ({len(subtitles)} cues)")
        return str(output_path)

    # ------------------------------------------------------------------ #
    # Subtitle construction (engine-agnostic, works from a flat word list)
    # ------------------------------------------------------------------ #
    def _build_subtitles(self, words, max_line_chars, max_duration):
        max_cue_chars = max_line_chars * MAX_LINES

        cues = []  # list of word-lists; each becomes one subtitle
        for segment in self._split_into_segments(words):
            cues.extend(self._balanced_split(segment, max_cue_chars, max_duration))

        subtitles = []
        for index, cue in enumerate(cues, start=1):
            text = self._wrap(self._join(cue), max_line_chars)
            subtitles.append(
                srt.Subtitle(
                    index=index,
                    start=timedelta(seconds=cue[0]["start"]),
                    end=timedelta(seconds=cue[-1]["end"]),
                    content=text,
                )
            )

        self._enforce_timing(subtitles)
        return subtitles

    @classmethod
    def _split_into_segments(cls, words, max_gap=PHRASE_GAP):
        """Split the flat word list at sentence ends and long pauses."""
        segments, current = [], []
        for word in words:
            if current and word["start"] - current[-1]["end"] > max_gap:
                segments.append(current)
                current = []
            current.append(word)
            if cls._is_sentence_end(word["text"]):
                segments.append(current)
                current = []
        if current:
            segments.append(current)
        return segments

    @staticmethod
    def _is_sentence_end(text):
        if not text.endswith(SENTENCE_ENDINGS):
            return False
        if text.lower() in ABBREVIATIONS:
            return False
        core = text.rstrip("".join(SENTENCE_ENDINGS))
        if len(core) == 1 and core.isalpha():  # initials like "A." or "J."
            return False
        return True

    @classmethod
    def _balanced_split(cls, words, max_cue_chars, max_duration):
        """Split one segment into ~equal cues that satisfy the constraints."""
        if not words:
            return []

        text_len = len(cls._join(words))
        duration = words[-1]["end"] - words[0]["start"]

        # Minimum cues needed to fit both budgets, then grow until every piece
        # actually fits (greedy packing to a target can still overshoot).
        n = max(1, math.ceil(text_len / max_cue_chars), math.ceil(duration / max_duration))
        while n <= len(words):
            pieces = cls._greedy_into_n(words, n)
            if all(cls._fits(p, max_cue_chars, max_duration) for p in pieces):
                return pieces
            n += 1
        return [[w] for w in words]  # pathological fallback: one word per cue

    @staticmethod
    def _greedy_into_n(words, n):
        """Greedily pack words into ~n pieces of roughly equal character length."""
        target = sum(len(w["text"]) + 1 for w in words) / n
        pieces, current, current_len = [], [], 0
        for word in words:
            wlen = len(word["text"]) + 1
            # Move on once we pass the target, but keep enough words to fill the
            # pieces that remain.
            if current and current_len + wlen > target and len(pieces) < n - 1:
                pieces.append(current)
                current, current_len = [], 0
            current.append(word)
            current_len += wlen
        if current:
            pieces.append(current)
        return pieces

    @classmethod
    def _fits(cls, words, max_cue_chars, max_duration):
        text_len = len(cls._join(words))
        duration = words[-1]["end"] - words[0]["start"]
        return text_len <= max_cue_chars and duration <= max_duration

    @staticmethod
    def _join(words):
        """Join words with spaces, except pieces flagged to glue onto the previous word."""
        text = ""
        for w in words:
            if text and not w.get("glue"):
                text += " "
            text += w["text"]
        return text

    @staticmethod
    def _wrap(text, max_line_chars):
        """Wrap a cue into at most two visually balanced lines."""
        if len(text) <= max_line_chars:
            return text

        words = text.split()
        best = None
        for i in range(1, len(words)):
            line1 = " ".join(words[:i])
            line2 = " ".join(words[i:])
            if len(line1) <= max_line_chars and len(line2) <= max_line_chars:
                imbalance = abs(len(line1) - len(line2))
                if best is None or imbalance < best[0]:
                    best = (imbalance, line1 + "\n" + line2)
        if best:
            return best[1]

        mid = len(words) // 2  # no in-limit split: break nearest the midpoint
        return " ".join(words[:mid]) + "\n" + " ".join(words[mid:])

    @staticmethod
    def _enforce_timing(subtitles):
        """Extend too-short cues and remove any overlap with the following cue."""
        min_dur = timedelta(seconds=MIN_DURATION)
        for i, sub in enumerate(subtitles):
            next_start = subtitles[i + 1].start if i + 1 < len(subtitles) else None
            if sub.end - sub.start < min_dur:
                wanted = sub.start + min_dur
                sub.end = min(wanted, next_start) if next_start else wanted
            if next_start and sub.end > next_start:
                sub.end = next_start


def main():
    parser = argparse.ArgumentParser(
        description="Convert audio files to SRT subtitles locally on Apple Silicon."
    )
    parser.add_argument("input", help="Path to the audio file (wav, mp3, m4a, flac, ...)")
    parser.add_argument("-o", "--output", help="Output SRT file path")
    parser.add_argument(
        "-m", "--model", default=DEFAULT_MODEL,
        help="turbo (default), large, parakeet, or a full Hugging Face model id",
    )
    parser.add_argument(
        "--max-chars", type=int, default=DEFAULT_MAX_LINE_CHARS,
        help=f"Maximum characters per subtitle line (default: {DEFAULT_MAX_LINE_CHARS})",
    )
    parser.add_argument(
        "--max-duration", type=float, default=DEFAULT_MAX_DURATION,
        help=f"Maximum seconds a cue stays on screen (default: {DEFAULT_MAX_DURATION})",
    )
    parser.add_argument(
        "--prompt", default=None,
        help="Domain terms / names to bias transcription, e.g. "
             "'ChatGPT, Claude, GPU, Harsh' (whisper models only)",
    )

    args = parser.parse_args()

    try:
        converter = AudioToSRT(model_size=args.model)
        output_file = converter.transcribe_to_srt(
            audio_path=args.input,
            output_path=args.output,
            max_chars_per_line=args.max_chars,
            max_duration=args.max_duration,
            prompt=args.prompt,
        )

        print(f"\nSuccess! SRT file created: {output_file}")
        print("\nTo use in DaVinci Resolve:")
        print("1. Import your video file")
        print("2. Right-click on the video in the Media Pool")
        print("3. Select 'Import Subtitle'")
        print(f"4. Choose the generated file: {output_file}")
        print("5. The subtitles will be automatically synced!")

    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
