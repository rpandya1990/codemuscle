from collections.abc import Iterator

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from codemuscle.infrastructure.database.base import Base
from codemuscle.infrastructure.database.models import Attempt, Problem, Topic  # noqa: F401
from codemuscle.infrastructure.database.session import get_session
from codemuscle.main import app


def test_problem_api_create_list_and_not_found_error() -> None:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    def override_session() -> Iterator[Session]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    try:
        client = TestClient(app)
        created = client.post(
            "/api/v1/problems",
            json={
                "title": "Binary Search",
                "url": "https://leetcode.com/problems/binary-search/",
                "difficulty": "EASY",
                "solution": "def binary_search():\n    pass",
                "topics": ["Binary Search"],
            },
        )
        missing_url = client.post("/api/v1/problems", json={"title": "Missing link"})
        listed = client.get("/api/v1/problems", params={"search": "binary", "page_size": 5000})
        topics = client.get("/api/v1/problems/topics")
        attempt = client.post(
            f"/api/v1/problems/{created.json()['id']}/attempts",
            json={
                "outcome": "SOLVED_INDEPENDENTLY",
            },
        )
        history = client.get(f"/api/v1/problems/{created.json()['id']}/attempts")
        missing = client.get("/api/v1/problems/00000000-0000-0000-0000-000000000000")
    finally:
        app.dependency_overrides.clear()

    assert created.status_code == 201
    assert created.json()["solution"] == "def binary_search():\n    pass"
    assert missing_url.status_code == 201
    assert listed.json()["total"] == 1
    assert topics.status_code == 200
    assert topics.json() == [{"id": created.json()["topics"][0]["id"], "name": "Binary Search"}]
    assert attempt.status_code == 201
    assert history.json()[0]["id"] == attempt.json()["id"]
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "PROBLEM_NOT_FOUND"


def test_focus_http_contract_and_progress_preservation() -> None:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    def override_session() -> Iterator[Session]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    try:
        client = TestClient(app)
        ids = [
            client.post(
                "/api/v1/problems",
                json={"title": f"Focus {i}", "difficulty": "EASY", "topics": ["Arrays"]},
            ).json()["id"]
            for i in range(3)
        ]
        problem_url = f"/api/v1/problems/{ids[0]}"
        attempt = client.post(problem_url + "/attempts", json={"outcome": "SOLVED_INDEPENDENTLY"})
        assert attempt.status_code == 201
        before = client.get(problem_url).json()
        history = client.get(problem_url + "/attempts").json()
        assert before["total_attempts"] == 1
        assert before["next_revision_date"] is not None
        changed = client.patch(problem_url, json={"interview_focus": True, "priority": 5})
        assert changed.status_code == 200
        after = changed.json()
        for field in [
            "total_attempts",
            "current_mastery_state",
            "next_revision_date",
            "successful_revision_streak",
        ]:
            assert after[field] == before[field]
        assert client.get(problem_url + "/attempts").json() == history
        assert (
            client.patch(problem_url, json={"notes": "keep focus"}).json()["interview_focus"]
            is True
        )
        assert client.patch(problem_url, json={"interview_focus": None}).status_code == 422
        bulk_url = "/api/v1/problems/interview-focus/bulk"
        success = client.post(
            bulk_url, json={"problem_ids": [*ids, ids[0]], "interview_focus": True}
        )
        assert success.status_code == 200
        assert success.json()["updated_count"] == 3
        missing = client.post(
            bulk_url,
            json={
                "problem_ids": [ids[0], "00000000-0000-0000-0000-000000000000"],
                "interview_focus": False,
            },
        )
        assert missing.status_code == 404
        assert client.get(problem_url).json()["interview_focus"] is True
        for bad_ids in [[], [ids[0]] * 26]:
            assert (
                client.post(
                    bulk_url, json={"problem_ids": bad_ids, "interview_focus": False}
                ).status_code
                == 422
            )
        topic = before["topics"][0]["id"]
        params = {
            "interview_focus": "true",
            "topic_id": topic,
            "difficulty": "EASY",
            "page_size": 1,
        }
        page1 = client.get("/api/v1/problems", params=params).json()
        page2 = client.get("/api/v1/problems", params={**params, "page": 2}).json()
        assert page1["total"] == page2["total"] == 3
        assert page1["items"][0]["id"] != page2["items"][0]["id"]
        client.post(problem_url + "/archive")
        assert client.get("/api/v1/problems", params=params).json()["total"] == 2
        assert (
            client.get("/api/v1/problems", params={**params, "archived": "true"}).json()["total"]
            == 1
        )
        assert (
            client.get("/api/v1/problems", params={**params, "difficulty": "HARD"}).json()["total"]
            == 0
        )
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_focus_queue_http_contract() -> None:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    def override_session() -> Iterator[Session]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    try:
        client = TestClient(app)
        assert (
            client.post(
                "/api/v1/queues", json={"available_minutes": 60, "source": "INVALID"}
            ).status_code
            == 422
        )
        legacy = client.post("/api/v1/queues", json={"available_minutes": 60})
        assert legacy.status_code == 201
        assert legacy.json()["source"] == "ENTIRE_LIBRARY"
        focus = client.post(
            "/api/v1/queues", json={"available_minutes": 60, "source": "INTERVIEW_FOCUS"}
        )
        assert focus.status_code == 201
        queue_id = focus.json()["id"]
        assert (
            client.get(f"/api/v1/queues/{queue_id}").json()["generation_empty_reason"]
            == "EMPTY_FOCUS"
        )
        problem = client.post("/api/v1/problems", json={"title": "Not eligible"}).json()
        failed = client.post(f"/api/v1/queues/{queue_id}/items", json={"problem_id": problem["id"]})
        assert failed.status_code == 409
        assert failed.json()["error"]["code"] == "FOCUS_PROBLEM_INELIGIBLE"
        assert client.get(f"/api/v1/queues/{queue_id}").json()["items"] == []
    finally:
        app.dependency_overrides.clear()
