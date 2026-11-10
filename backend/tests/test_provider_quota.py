from unittest.mock import Mock, patch

import pytest

import db
import football_client
from football_client import FootballDataError


def response(status=200, headers=None):
    result = Mock(status_code=status, ok=status < 400, headers=headers or {})
    result.json.return_value = {"matches": []}
    return result


def test_429_stops_other_endpoints_and_respects_reset_time():
    with patch("time.time", return_value=1000), patch(
        "football_client.requests.get", return_value=response(429, {"X-RequestCounter-Reset": "23"})
    ) as upstream:
        for path in ("/teams/81", "/competitions/CL/standings", "/teams/81"):
            with pytest.raises(FootballDataError) as error:
                football_client.get(path)
            assert error.value.status_code == 429
        assert upstream.call_count == 1

    with patch("time.time", return_value=1024), patch(
        "football_client.requests.get", return_value=response()
    ) as upstream:
        assert football_client.get("/teams/81") == {"matches": []}
        assert upstream.call_count == 1


def test_stale_data_during_cooldown_does_not_retry_upstream():
    db.cache_set("/teams/81", {"name": "Barcelona"}, ttl_seconds=-1)
    with patch("football_client.requests.get", return_value=response(429)) as upstream:
        assert football_client.get("/teams/81") == {"name": "Barcelona"}
        assert football_client.get("/teams/81") == {"name": "Barcelona"}
        assert upstream.call_count == 1


def test_cold_requests_obey_one_provider_budget(monkeypatch):
    monkeypatch.setenv("FOOTBALL_REQUESTS_PER_MINUTE", "2")
    with patch("time.time", return_value=1000), patch(
        "football_client.requests.get", return_value=response()
    ) as upstream:
        football_client.get("/teams/81")
        football_client.get("/teams/86")
        with pytest.raises(FootballDataError) as error:
            football_client.get("/competitions/CL/standings")
        assert error.value.status_code == 429
        assert upstream.call_count == 2
        # Fresh cache hits do not spend the remaining request budget.
        football_client.get("/teams/81")
        assert upstream.call_count == 2


def test_forbidden_resource_is_not_requested_on_every_page_load():
    with patch("football_client.requests.get", return_value=response(403)) as upstream:
        for _ in range(3):
            with pytest.raises(FootballDataError) as error:
                football_client.get("/competitions/CL/matches")
            assert error.value.status_code == 403
        assert upstream.call_count == 1


@pytest.mark.parametrize("headers", [{"Retry-After": "45"}, {"Retry-After": "bad"}])
def test_retry_after_also_suppresses_retries(headers):
    with patch("football_client.requests.get", return_value=response(429, headers)) as upstream:
        for path in ("/teams/81", "/teams/86"):
            with pytest.raises(FootballDataError):
                football_client.get(path)
        assert upstream.call_count == 1


def test_last_available_call_starts_cooldown_without_waiting_for_429():
    with patch("football_client.requests.get", return_value=response(headers={
        "X-Requests-Available-Minute": "0", "X-RequestCounter-Reset": "20",
    })) as upstream:
        football_client.get("/teams/81")
        with pytest.raises(FootballDataError):
            football_client.get("/teams/86")
        assert upstream.call_count == 1


def test_concurrent_different_paths_share_the_budget(monkeypatch):
    from concurrent.futures import ThreadPoolExecutor

    monkeypatch.setenv("FOOTBALL_REQUESTS_PER_MINUTE", "2")

    def fetch(index):
        try:
            football_client.get(f"/teams/{index}")
            return True
        except FootballDataError as error:
            assert error.status_code == 429
            return False

    with patch("football_client.requests.get", return_value=response()) as upstream:
        with ThreadPoolExecutor(max_workers=8) as workers:
            outcomes = list(workers.map(fetch, range(8)))
        assert outcomes.count(True) == 2
        assert upstream.call_count == 2


def test_club_profile_keeps_cached_sections_when_another_section_is_limited(client):
    db.cache_set("/competitions/CL/teams", {"teams": [{
        "id": 81, "name": "FC Barcelona", "shortName": "Barcelona", "tla": "FCB", "crest": "barca.svg",
    }]}, 3600)
    db.cache_set("/teams/81", {"name": "FC Barcelona", "venue": "Camp Nou", "squad": [
        {"id": 8, "name": "Pedri", "position": "Midfield"},
    ]}, 3600)
    with patch("football_client.requests.get", return_value=response(429)) as upstream:
        for _ in range(2):
            result = client.get("/teams/detail?league=CL&name=FC%20Barcelona")
            assert result.status_code == 200
            data = result.get_json()
            assert data["squad"][0]["name"] == "Pedri"
            assert data["venue"] == "Camp Nou"
            assert "recent_matches" in data["load_errors"]
            assert "upcoming_matches" in data["load_errors"]
            assert "standing" in data["load_errors"]
        assert upstream.call_count == 1
