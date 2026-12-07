import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, "src")

import jiwer  # noqa: E402
import textgrids  # noqa: E402
from scipy.optimize import linear_sum_assignment  # noqa: E402

from meeting_minutes import config, transcribe  # noqa: E402


def to_wav_channel0(src: str, dst: str) -> None:
    ffmpeg = config.load_config()["media"]["ffmpeg"]
    subprocess.run(
        [ffmpeg, "-y", "-i", src, "-af", "pan=mono|c0=c0", "-ar", "16000", "-vn", dst],
        check=True,
        capture_output=True,
    )

PUNCT = set("，。！？、；：“”‘’（）《》【】…—·,.!?;:\"'()<>[] \n\t\r")


def normalize(text: str) -> str:
    return "".join(ch for ch in text if ch not in PUNCT)


def load_reference(textgrid_path: str) -> tuple[str, list[dict]]:
    grid = textgrids.TextGrid(textgrid_path)
    segments = []
    for speaker in grid.keys():
        for interval in grid[speaker]:
            text = interval.text.strip()
            if text:
                segments.append(
                    {
                        "speaker": speaker,
                        "start": float(interval.xmin),
                        "end": float(interval.xmax),
                        "text": text,
                    }
                )
    segments.sort(key=lambda seg: seg["start"])
    return "".join(seg["text"] for seg in segments), segments


def overlap(a_start, a_end, b_start, b_end) -> float:
    return max(0.0, min(a_end, b_end) - max(a_start, b_start))


def speaker_attribution(hyp_segments: list[dict], ref_segments: list[dict]) -> float:
    hyp_speakers = sorted({seg["speaker"] for seg in hyp_segments})
    ref_speakers = sorted({seg["speaker"] for seg in ref_segments})
    hyp_segments_sec = [
        {"speaker": s["speaker"], "start": s["start"] / 1000, "end": s["end"] / 1000}
        for s in hyp_segments
    ]
    cost = [[0.0] * len(ref_speakers) for _ in hyp_speakers]
    for i, hs in enumerate(hyp_speakers):
        for j, rs in enumerate(ref_speakers):
            total = 0.0
            for seg in hyp_segments_sec:
                if seg["speaker"] != hs:
                    continue
                for ref in ref_segments:
                    if ref["speaker"] == rs:
                        total += overlap(seg["start"], seg["end"], ref["start"], ref["end"])
            cost[i][j] = -total
    rows, cols = linear_sum_assignment(cost)
    mapping = {hyp_speakers[r]: ref_speakers[c] for r, c in zip(rows, cols)}

    correct = 0.0
    total = 0.0
    for seg in hyp_segments_sec:
        dur = seg["end"] - seg["start"]
        total += dur
        best_ref = None
        best_ov = 0.0
        for ref in ref_segments:
            ov = overlap(seg["start"], seg["end"], ref["start"], ref["end"])
            if ov > best_ov:
                best_ov, best_ref = ov, ref["speaker"]
        if best_ref == mapping[seg["speaker"]]:
            correct += dur
    return correct / total if total else 0.0


def main() -> None:
    audio_path = sys.argv[1]
    textgrid_path = sys.argv[2]
    wav_path = "data/ali/meeting.16k.wav"

    to_wav_channel0(audio_path, wav_path)
    start = time.time()
    hyp_segments = transcribe.transcribe(wav_path)
    elapsed = time.time() - start

    ref_text, ref_segments = load_reference(textgrid_path)
    hyp_text = "".join(seg["text"] for seg in hyp_segments)
    cer = jiwer.cer(normalize(ref_text), normalize(hyp_text))
    attribution = speaker_attribution(hyp_segments, ref_segments)
    duration = hyp_segments[-1]["end"] / 1000 if hyp_segments else 0.0

    result = {
        "audio": audio_path,
        "duration_seconds": round(duration, 1),
        "transcribe_seconds": round(elapsed, 1),
        "rtf": round(elapsed / duration, 3) if duration else None,
        "reference_chars": len(normalize(ref_text)),
        "hypothesis_chars": len(normalize(hyp_text)),
        "cer": round(cer, 4),
        "char_accuracy": round(1 - cer, 4),
        "reference_speakers": len({s["speaker"] for s in ref_segments}),
        "detected_speakers": len({s["speaker"] for s in hyp_segments}),
        "speaker_attribution_accuracy": round(attribution, 4),
        "hyp_segments": len(hyp_segments),
        "ref_segments": len(ref_segments),
    }
    out_dir = Path("runs")
    out_dir.mkdir(exist_ok=True)
    (out_dir / "eval-R8001_M8004_MS801.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (out_dir / "R8001_M8004_MS801.hyp.json").write_text(
        json.dumps(hyp_segments, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (out_dir / "R8001_M8004_MS801.ref.json").write_text(
        json.dumps(ref_segments, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
