from __future__ import annotations

import argparse
import json

from youtube_drive_study.pipeline import build_study_pack


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build local study packs from YouTube URLs or local video files.")
    parser.add_argument("--url", action="append", default=[], help="YouTube video URL. Repeat for multiple videos.")
    parser.add_argument("--file", action="append", default=[], help="Local video file path. Repeat for multiple files.")
    parser.add_argument("--languages", nargs="*", default=["ko", "en"], help="Preferred transcript languages.")
    parser.add_argument("--output-dir", default="output", help="Local directory for generated study packs.")
    parser.add_argument("--whisper-model", default="medium", help="Whisper model name for fallback transcription.")
    parser.add_argument("--skip-captures", action="store_true", help="Skip representative frame capture.")
    parser.add_argument("--skip-slides", action="store_true", help="Skip PPTX slide generation.")
    parser.add_argument("--no-keep-video", action="store_true", help="Remove downloaded YouTube video files after artifacts are generated.")
    parser.add_argument("--json", action="store_true", help="Print structured result as JSON.")
    return parser.parse_args()


def run() -> int:
    args = parse_args()
    if not args.url and not args.file:
        raise SystemExit("Provide at least one --url or --file input.")

    results: list[dict[str, str | None]] = []
    for url in args.url:
        results.append(
            build_study_pack(
                input_url=url,
                output_dir=args.output_dir,
                languages=tuple(args.languages),
                whisper_model=args.whisper_model,
                skip_captures=args.skip_captures,
                skip_slides=args.skip_slides,
                keep_video=not args.no_keep_video,
            )
        )

    for file_path in args.file:
        results.append(
            build_study_pack(
                input_file=file_path,
                output_dir=args.output_dir,
                languages=tuple(args.languages),
                whisper_model=args.whisper_model,
                skip_captures=args.skip_captures,
                skip_slides=args.skip_slides,
                keep_video=not args.no_keep_video,
            )
        )

    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        for result in results:
            print(result["title"])
            print(f"  notes: {result['notes_path']}")
            if result.get("slides_path"):
                print(f"  slides: {result['slides_path']}")
            if result.get("slide_error"):
                print(f"  slide_error: {result['slide_error']}")
            print(f"  artifacts: {result['artifacts_path']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
