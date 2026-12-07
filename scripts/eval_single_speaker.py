import json
import sys
import time

sys.path.insert(0, "src")

import jiwer  # noqa: E402
import textgrids  # noqa: E402

from meeting_minutes import transcribe  # noqa: E402

PUNCT = set("，。！？、；：“”‘’（）《》【】…—·,.!?;:\"'()<>[] \n\t\r")


def norm(text: str) -> str:
    return "".join(ch for ch in text if ch not in PUNCT)


def main() -> None:
    wav_path = sys.argv[1]
    textgrid_path = sys.argv[2]
    tier_name = sys.argv[3]

    grid = textgrids.TextGrid(textgrid_path)
    ref_text = "".join(iv.text.strip() for iv in grid[tier_name] if iv.text.strip())

    start = time.time()
    hyp_segments = transcribe.transcribe(wav_path)
    elapsed = time.time() - start
    hyp_text = "".join(seg["text"] for seg in hyp_segments)

    cer = jiwer.cer(norm(ref_text), norm(hyp_text))
    duration = hyp_segments[-1]["end"] / 1000 if hyp_segments else 0.0
    result = {
        "tier": tier_name,
        "duration_seconds": round(duration, 1),
        "transcribe_seconds": round(elapsed, 1),
        "reference_chars": len(norm(ref_text)),
        "hypothesis_chars": len(norm(hyp_text)),
        "cer": round(cer, 4),
        "char_accuracy": round(1 - cer, 4),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
