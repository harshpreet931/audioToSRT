#!/usr/bin/env python3
"""
Batch Audio to SRT Converter
Process every audio file in a directory, reusing one loaded model.
"""

import argparse
import sys
from pathlib import Path

from audio_to_srt import (
    DEFAULT_MODEL,
    DEFAULT_MAX_DURATION,
    DEFAULT_MAX_LINE_CHARS,
    AudioToSRT,
)

AUDIO_EXTENSIONS = (".wav", ".mp3", ".m4a", ".flac", ".ogg", ".aac")


def find_audio_files(input_path: Path):
    """Return audio files in a directory, case-insensitive on the extension."""
    return sorted(
        p for p in input_path.iterdir()
        if p.is_file() and p.suffix.lower() in AUDIO_EXTENSIONS
    )


def batch_convert(
    input_dir,
    output_dir=None,
    model_size=DEFAULT_MODEL,
    max_chars_per_line=DEFAULT_MAX_LINE_CHARS,
    max_duration=DEFAULT_MAX_DURATION,
    prompt=None,
):
    """Convert all audio files in a directory to SRT files."""
    input_path = Path(input_dir)
    if not input_path.exists():
        raise FileNotFoundError(f"Input directory not found: {input_dir}")

    audio_files = find_audio_files(input_path)
    if not audio_files:
        print(f"No audio files found in {input_dir}")
        return

    print(f"Found {len(audio_files)} audio file(s)")

    if output_dir:
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
    else:
        output_path = input_path

    # Load the model once and reuse it for every file.
    converter = AudioToSRT(model_size=model_size)

    successful = 0
    failed = 0
    for i, audio_file in enumerate(audio_files, 1):
        try:
            print(f"\n[{i}/{len(audio_files)}] Processing: {audio_file.name}")
            output_file = output_path / audio_file.with_suffix(".srt").name
            converter.transcribe_to_srt(
                audio_path=str(audio_file),
                output_path=str(output_file),
                max_chars_per_line=max_chars_per_line,
                max_duration=max_duration,
                prompt=prompt,
            )
            successful += 1
        except Exception as e:
            print(f"Failed to process {audio_file.name}: {e}")
            failed += 1

    print("\nBatch processing complete!")
    print(f"Successful: {successful}")
    print(f"Failed: {failed}")


def main():
    parser = argparse.ArgumentParser(
        description="Batch convert audio files to SRT subtitle files"
    )
    parser.add_argument("input_dir", help="Directory containing audio files")
    parser.add_argument("-o", "--output-dir", help="Output directory for SRT files")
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
        help="Domain terms / names to bias transcription (whisper models only)",
    )

    args = parser.parse_args()

    try:
        batch_convert(
            input_dir=args.input_dir,
            output_dir=args.output_dir,
            model_size=args.model,
            max_chars_per_line=args.max_chars,
            max_duration=args.max_duration,
            prompt=args.prompt,
        )
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
