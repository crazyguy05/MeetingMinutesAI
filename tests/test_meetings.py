import io


def _upload(client, name="hello.mp3", content=b"\x00" * 1024, mime="audio/mpeg"):
    return client.post(
        "/meetings",
        files={"file": (name, io.BytesIO(content), mime)},
    )


def test_upload_runs_pipeline_and_completes(auth_client):
    r = _upload(auth_client)
    assert r.status_code == 201, r.text
    mid = r.json()["meeting_id"]

    # BackgroundTasks in TestClient run after response is sent.
    r = auth_client.get(f"/meetings/{mid}")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "completed"
    assert body["summary"]["title"] == "Test Meeting"
    assert body["summary"]["participants"] == ["Speaker A", "Speaker B"]
    assert len(body["utterances"]) == 2


def test_list_only_returns_own_meetings(client):
    r1 = client.post("/auth/signup", json={"email": "u1@x.com", "password": "longenough123", "name": "U1"})
    r2 = client.post("/auth/signup", json={"email": "u2@x.com", "password": "longenough123", "name": "U2"})
    t1 = r1.json()["access_token"]
    t2 = r2.json()["access_token"]

    client.headers.update({"Authorization": f"Bearer {t1}"})
    assert _upload(client, name="u1.mp3").status_code == 201

    client.headers.update({"Authorization": f"Bearer {t2}"})
    r = client.get("/meetings")
    assert r.status_code == 200
    assert r.json()["meetings"] == []


def test_upload_rejects_bad_mime(auth_client):
    r = _upload(auth_client, name="bad.txt", content=b"hello", mime="text/plain")
    assert r.status_code == 415


def test_upload_rejects_empty(auth_client):
    r = _upload(auth_client, content=b"")
    assert r.status_code == 400


def test_update_and_export(auth_client):
    r = _upload(auth_client)
    mid = r.json()["meeting_id"]
    # Edit summary
    new_summary = {
        "title": "Edited Title",
        "overview": "Edited.",
        "key_points": ["one"],
        "decisions": [],
        "action_items": [],
        "participants": ["X"],
    }
    r = auth_client.put(f"/meetings/{mid}/summary", json={"summary": new_summary})
    assert r.status_code == 200
    assert r.json()["summary"]["title"] == "Edited Title"

    # Export markdown
    r = auth_client.get(f"/meetings/{mid}/export.md")
    assert r.status_code == 200
    assert "Edited Title" in r.text
    assert "## Key Points" in r.text

    # Delete
    r = auth_client.delete(f"/meetings/{mid}")
    assert r.status_code == 204
    assert auth_client.get(f"/meetings/{mid}").status_code == 404


def test_search_filter(auth_client):
    r = _upload(auth_client, name="alpha.mp3")
    auth_client.get(f"/meetings/{r.json()['meeting_id']}")  # ensure ready

    r = auth_client.get("/meetings?q=Test")
    assert r.status_code == 200
    assert len(r.json()["meetings"]) == 1

    r = auth_client.get("/meetings?q=zzz-nope")
    assert r.json()["meetings"] == []
