import json
import sys

sys.path.insert(0, "src")

from meeting_minutes import store  # noqa: E402

job = store.list_jobs(1)[0]
print("任务", job["id"], "状态", job["status"], "时长", job["duration_seconds"])
if job["transcript"]:
    print("说话人", job["transcript"]["speakers"], "段落", len(job["transcript"]["segments"]))
print(json.dumps(job["minutes"], ensure_ascii=False, indent=2))
