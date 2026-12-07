from __future__ import annotations

import json
from pathlib import Path

from meeting_minutes import audio, minutes, store, transcribe


def run(job_id: str) -> None:
    store.update_job(job_id, status="processing")
    try:
        _process(job_id)
    except Exception as exc:
        store.update_job(job_id, status="failed", error=str(exc))
        raise


def _process(job_id: str) -> None:
    job = store.get_job(job_id)
    if job is None:
        raise ValueError(f"任务不存在: {job_id}")

    audio_path = Path(job["audio_path"])
    wav_path = audio_path.with_suffix(".16k.wav")
    audio.to_wav_16k_mono(str(audio_path), str(wav_path))

    segments = transcribe.transcribe(str(wav_path))
    duration = segments[-1]["end"] / 1000 if segments else 0.0
    speakers = sorted({seg["speaker"] for seg in segments})
    transcript = {
        "duration_seconds": duration,
        "speakers": speakers,
        "segments": segments,
    }
    store.update_job(
        job_id,
        duration_seconds=duration,
        transcript=json.dumps(transcript, ensure_ascii=False),
    )

    result = minutes.build_minutes(segments)
    store.update_job(
        job_id,
        minutes=json.dumps(result, ensure_ascii=False),
        status="done",
    )
