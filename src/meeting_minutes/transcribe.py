from __future__ import annotations

from typing import Any

from funasr import AutoModel

from meeting_minutes import config

_model: AutoModel | None = None


def _model_instance() -> AutoModel:
    global _model
    if _model is None:
        cfg = config.load_config()["asr"]
        _model = AutoModel(
            model=cfg["model"],
            vad_model=cfg["vad_model"],
            punc_model=cfg["punc_model"],
            spk_model=cfg["spk_model"],
            device=cfg["device"],
            disable_update=True,
        )
    return _model


def transcribe(wav_path: str) -> list[dict[str, Any]]:
    """转写音频并区分说话人，返回带说话人标注与时间戳的语句列表。"""
    cfg = config.load_config()["asr"]
    model = _model_instance()
    result = model.generate(input=wav_path, batch_size_s=cfg["batch_size_s"])
    segments: list[dict[str, Any]] = []
    for item in result:
        for sentence in item.get("sentence_info", []):
            segments.append(
                {
                    "speaker": f"说话人{int(sentence['spk']) + 1}",
                    "start": int(sentence["start"]),
                    "end": int(sentence["end"]),
                    "text": sentence["text"],
                }
            )
    return segments
