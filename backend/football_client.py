import json
import os
import threading
import time
import math
from email.utils import parsedate_to_datetime

import requests

import db

BASE_URL = "https://api.football-data.org/v4"

TTL_TEAMS = 86400  # 24h
TTL_STANDINGS = 1800  # 30m
TTL_FINISHED_MATCHES = 86400  # 24h
TTL_LIVE_FIXTURES = 60  # 60s
DEFAULT_TTL = 180  # 3m
TTL_UPCOMING = 900  # 15m: future schedules do not need live-score polling
_BUDGET_KEY = "football-data:request-times"
_COOLDOWN_KEY = "football-data:cooldown"
_quota_lock = threading.Lock()

_locks = {}
_locks_guard = threading.Lock()


def _get_lock(key):
    with _locks_guard:
        return _locks.setdefault(key, threading.Lock())


class FootballDataError(Exception):
    def __init__(self, message, status_code=502, data=None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.data = data


def _headers():
    api_key = os.getenv("FOOTBALL_API_KEY")
    return {"X-Auth-Token": api_key}


def _cache_key(path, params):
    if params:
        normalized = json.dumps(params, sort_keys=True, default=str)
        return f"{path}?{normalized}"
    return path


def _resolve_ttl(path, params):
    if "/teams" in path and "/matches" not in path:
        return TTL_TEAMS
    if "/standings" in path:
        return TTL_STANDINGS
    if params and params.get("status") == "FINISHED":
        return TTL_FINISHED_MATCHES
    if params and params.get("dateFrom") and params.get("dateFrom") == params.get("dateTo"):
        return TTL_LIVE_FIXTURES
    if params and params.get("status") in ("SCHEDULED", "SCHEDULED,TIMED"):
        return TTL_UPCOMING
    return DEFAULT_TTL


def _rate_limit_error(seconds):
    seconds = max(1, math.ceil(seconds))
    return FootballDataError(
        f"Football data rate limit reached. Try again in {seconds} seconds.",
        status_code=429,
        data={"retry_after": seconds},
    )


def _reserve_request():
    # The deployed server has one worker with eight threads. Persist the rolling
    # budget so a restart doesn't immediately spend another minute's quota.
    with _quota_lock:
        now = time.time()
        cooldown, _ = db.cache_get(_COOLDOWN_KEY)
        if cooldown is not None and cooldown > now:
            raise _rate_limit_error(cooldown - now)
        history, _ = db.cache_get(_BUDGET_KEY)
        history = [stamp for stamp in (history or []) if stamp > now - 60]
        try:
            limit = max(1, int(os.getenv("FOOTBALL_REQUESTS_PER_MINUTE", "10")))
        except ValueError:
            limit = 10
        if len(history) >= limit:
            raise _rate_limit_error(history[0] + 60 - now)
        db.cache_set(_BUDGET_KEY, [*history, now], 60)


def _retry_delay(response):
    headers = getattr(response, "headers", {})
    for name in ("Retry-After", "X-RequestCounter-Reset"):
        value = headers.get(name)
        if value is None:
            continue
        try:
            seconds = float(value)
        except (TypeError, ValueError):
            try:
                seconds = parsedate_to_datetime(value).timestamp() - time.time()
            except (TypeError, ValueError, OverflowError):
                continue
        if math.isfinite(seconds) and seconds > 0:
            return math.ceil(seconds)
    return 60


def _cool_down(seconds):
    with _quota_lock:
        current, _ = db.cache_get(_COOLDOWN_KEY)
        until = max(current or 0, time.time() + seconds)
        db.cache_set(_COOLDOWN_KEY, until, until - time.time())


def get(path, params=None, ttl_seconds=None):
    """GET an endpoint under football-data.org's v4 API backed by SQLite SWR cache.

    - If fresh (< TTL), returns in <1ms without hitting upstream.
    - Tailored TTLs:
        - Teams: 86,400s (24h)
        - Standings: 1,800s (30m)
        - Finished matches: 86,400s (24h)
        - Today's live fixtures: 60s
    - On 429 (Rate Limit) or network failure:
        - Returns stale cached data if present (stale-while-revalidate).
        - Raises FootballDataError if cold cache.
    """
    cache_key = _cache_key(path, params)
    cached_data, is_stale = db.cache_get(cache_key)

    if cached_data is not None and not is_stale:
        return cached_data

    lock = _get_lock(cache_key)
    with lock:
        # Re-check cache inside lock to coalesce concurrent identical requests
        cached_data, is_stale = db.cache_get(cache_key)
        if cached_data is not None and not is_stale:
            return cached_data

        ttl = ttl_seconds if ttl_seconds is not None else _resolve_ttl(path, params)

        denied, expired = db.cache_get(f"football-data:denied:{cache_key}")
        if denied and not expired:
            raise FootballDataError(denied, status_code=403)
        try:
            _reserve_request()
        except FootballDataError:
            if cached_data is not None:
                return cached_data
            raise

        try:
            response = requests.get(
                f"{BASE_URL}{path}",
                headers=_headers(),
                params=params,
                timeout=10,
            )
        except requests.exceptions.RequestException as e:
            if cached_data is not None:
                return cached_data
            raise FootballDataError(f"Could not reach football-data.org: {e}", status_code=502)

        if response.status_code == 403:
            message = "This competition isn't available on the current football-data.org plan."
            db.cache_set(f"football-data:denied:{cache_key}", message, 3600)
            raise FootballDataError(message, status_code=403)
        if response.status_code == 429:
            delay = _retry_delay(response)
            _cool_down(delay)
            if cached_data is not None:
                return cached_data
            raise _rate_limit_error(delay)
        if getattr(response, "headers", {}).get("X-Requests-Available-Minute") == "0":
            _cool_down(_retry_delay(response))
        if not response.ok:
            if cached_data is not None:
                return cached_data
            raise FootballDataError(
                f"Unexpected football-data.org response ({response.status_code}).",
                status_code=502,
            )

        try:
            data = response.json()
        except Exception as e:
            if cached_data is not None:
                return cached_data
            raise FootballDataError(f"Invalid JSON from football-data.org: {e}", status_code=502)

        db.cache_set(cache_key, data, ttl)
        return data
