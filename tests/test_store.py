from meeting_minutes import store


def test_job_lifecycle(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB_PATH", tmp_path / "t.sqlite3")
    store.init_db()

    job_id = store.create_job("a.wav", "a.wav")
    assert store.get_job(job_id)["status"] == "pending"

    store.update_job(job_id, status="done", transcript='{"segments": []}')
    job = store.get_job(job_id)
    assert job["status"] == "done"
    assert job["transcript"] == {"segments": []}
    assert len(store.list_jobs()) == 1
