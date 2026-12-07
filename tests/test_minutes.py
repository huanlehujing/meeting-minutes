from meeting_minutes import minutes


def test_format_timestamp():
    assert minutes._format_timestamp(0) == "00:00"
    assert minutes._format_timestamp(61000) == "01:01"
    assert minutes._format_timestamp(3661000) == "61:01"


def test_render_transcript():
    segments = [{"speaker": "说话人1", "start": 0, "end": 1000, "text": "你好"}]
    assert minutes.render_transcript(segments) == "[00:00] 说话人1: 你好"
