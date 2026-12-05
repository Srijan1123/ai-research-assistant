from fastapi.testclient import TestClient

from app import main


client = TestClient(main.app)


def test_approved_job_quality_status(monkeypatch):
    def fake_run_research(job_id, topic, max_tasks, on_step=None):
        if on_step:
            on_step("planner")
            on_step("reviewer")
        return {
            "plan": [],
            "review": {"approved": True, "score": 9, "issues": []},
            "sources": [{"id": 1}],
            "files": {},
        }

    monkeypatch.setattr(main, "run_research", fake_run_research)

    response = client.post(
        "/research",
        json={"topic": "AI in healthcare", "max_tasks": 2},
    )

    assert response.status_code == 202
    job_id = response.json()["job_id"]

    status = client.get(f"/research/{job_id}")

    assert status.status_code == 200
    assert status.json()["status"] == "completed"
    assert status.json()["quality_status"] == "approved"
    assert status.json()["sources_count"] == 1


def test_not_approved_job_quality_status(monkeypatch):
    def fake_run_research(job_id, topic, max_tasks, on_step=None):
        return {
            "plan": [],
            "review": {
                "approved": False,
                "score": 5,
                "issues": ["Unsupported claims"],
            },
            "sources": [{"id": 1}],
            "files": {},
        }

    monkeypatch.setattr(main, "run_research", fake_run_research)

    response = client.post(
        "/research",
        json={"topic": "AI in education", "max_tasks": 2},
    )

    job_id = response.json()["job_id"]
    status = client.get(f"/research/{job_id}")

    assert status.status_code == 200
    assert status.json()["status"] == "completed"
    assert status.json()["quality_status"] == "not_approved"


def test_failed_job_quality_status(monkeypatch):
    def fake_run_research(job_id, topic, max_tasks, on_step=None):
        raise RuntimeError("Simulated research failure")

    monkeypatch.setattr(main, "run_research", fake_run_research)

    response = client.post(
        "/research",
        json={"topic": "AI in robotics", "max_tasks": 2},
    )

    job_id = response.json()["job_id"]
    status = client.get(f"/research/{job_id}")

    assert status.status_code == 200
    assert status.json()["status"] == "failed"
    assert status.json()["quality_status"] == "not_reviewed"
    assert "Simulated research failure" in status.json()["error"]
