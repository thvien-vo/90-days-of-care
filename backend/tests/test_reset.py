from fastapi.testclient import TestClient

from app.main import app
from tests.test_api_calls import DEMO_LINES, talk, wav


def test_dat_lai_demo_ve_nhu_moi():
    with TestClient(app) as client:
        def view():
            return [client.get(p).json() for p in ("/api/patients", "/api/patients/1", "/api/radar")] + [
                {k: v for k, v in client.get("/api/queue").json().items() if k != "now"}
            ]

        before = view()
        call = talk(client, DEMO_LINES)
        client.put(f"/api/calls/{call['id']}/audio/8", params={"clip_start_ms": 0}, content=wav())
        client.post("/api/patients/2/call")
        client.delete("/api/memories/2", params={"staff": "Điều dưỡng Lan"})
        assert view() != before and list(app.state.settings.audio_dir.glob("*.wav"))

        assert client.post("/api/reset").status_code == 200
        assert view() == before
        assert not list(app.state.settings.audio_dir.glob("*.wav"))
        assert "cháu ngoại sắp thi" in talk(client, DEMO_LINES[:3])["turns"][-1]["text"]
