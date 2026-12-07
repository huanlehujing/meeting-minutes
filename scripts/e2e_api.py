import sys
import time

import requests

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8787"
CODE = "469213"
AUDIO = "data/samples/asr_example_zh.wav"

session = requests.Session()
session.post(f"{BASE}/api/login", json={"code": CODE}).raise_for_status()

with open(AUDIO, "rb") as f:
    response = session.post(f"{BASE}/api/jobs", files={"file": (AUDIO, f, "audio/wav")})
response.raise_for_status()
job_id = response.json()["id"]
print("job", job_id)

while True:
    job = session.get(f"{BASE}/api/jobs/{job_id}").json()
    print("status", job["status"])
    if job["status"] in ("done", "failed"):
        if job["error"]:
            print("error", job["error"])
        if job["transcript"]:
            print("speakers", job["transcript"]["speakers"])
        if job["minutes"]:
            print("title", job["minutes"]["title"])
        break
    time.sleep(3)
