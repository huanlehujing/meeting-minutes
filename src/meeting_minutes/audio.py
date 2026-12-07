import subprocess

from meeting_minutes import config

_ffmpeg_path: str | None = None


def _ffmpeg() -> str:
    global _ffmpeg_path
    if _ffmpeg_path is None:
        _ffmpeg_path = config.load_config()["media"]["ffmpeg"]
    return _ffmpeg_path


def to_wav_16k_mono(src: str, dst: str) -> None:
    """把任意格式音频转为 16kHz 单声道 wav，供转写模型读取。"""
    subprocess.run(
        [_ffmpeg(), "-y", "-i", src, "-ac", "1", "-ar", "16000", "-vn", dst],
        check=True,
        capture_output=True,
    )
