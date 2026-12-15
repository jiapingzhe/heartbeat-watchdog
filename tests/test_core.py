import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from heartbeat_watchdog.core import check_heartbeat


def make_heartbeat(tmp_path, age_seconds, now=1_000_000.0):
    path = tmp_path / "heartbeat"
    path.touch()
    os.utime(path, (now - age_seconds, now - age_seconds))
    return path, now


def test_fresh_heartbeat_is_ok(tmp_path):
    path, now = make_heartbeat(tmp_path, age_seconds=60)
    result = check_heartbeat(path, max_age_seconds=1800, now=now)
    assert result.status == "ok"
    assert result.age_seconds == 60


def test_old_heartbeat_is_stale(tmp_path):
    path, now = make_heartbeat(tmp_path, age_seconds=3600)
    result = check_heartbeat(path, max_age_seconds=1800, now=now)
    assert result.status == "stale"


def test_missing_heartbeat(tmp_path):
    result = check_heartbeat(tmp_path / "nope", now=1_000_000.0)
    assert result.status == "missing"
    assert result.age_seconds is None


def test_transitions_reported_once(tmp_path):
    path, now = make_heartbeat(tmp_path, age_seconds=60)
    state = tmp_path / "state.json"

    first = check_heartbeat(path, max_age_seconds=1800, state_path=state, now=now)
    assert first.transition is None

    stale = check_heartbeat(
        path, max_age_seconds=1800, state_path=state, now=now + 3600
    )
    assert stale.transition == "went_stale"

    still_stale = check_heartbeat(
        path, max_age_seconds=1800, state_path=state, now=now + 3900
    )
    assert still_stale.transition is None

    os.utime(path, (now + 4000, now + 4000))
    recovered = check_heartbeat(
        path, max_age_seconds=1800, state_path=state, now=now + 4000
    )
    assert recovered.transition == "recovered"


def test_disable_flag_silences_check(tmp_path):
    path, now = make_heartbeat(tmp_path, age_seconds=99999)
    flag = tmp_path / "watchdog-off"
    flag.touch()
    result = check_heartbeat(
        path, max_age_seconds=1800, disable_path=flag, now=now
    )
    assert result.status == "disabled"
