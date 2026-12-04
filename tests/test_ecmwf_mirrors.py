"""ECMWF mirror fallback: a mirror that answers the run index but fails on the data must not end the build."""
import datetime as dt

import pytest

from fishershour_pipeline.sources import ecmwf

RUN = dt.datetime(2026, 12, 4, 0)
AWS, ECMWF = "https://aws.example", "https://ecmwf.example"


def test_falls_back_to_the_next_mirror(monkeypatch):
    def fake_get(url, byte_range=None, timeout=60.0):
        if url.startswith(AWS):
            raise RuntimeError("503")
        return b"ok"
    monkeypatch.setattr(ecmwf, "http_get", fake_get)
    failed = {}
    assert ecmwf.get_with_fallback([AWS, ECMWF], RUN, "oper", 0, "index", None, failed) == b"ok"
    assert failed == {AWS: 1}


def test_a_failing_mirror_is_skipped_after_three_failures(monkeypatch):
    calls = []

    def fake_get(url, byte_range=None, timeout=60.0):
        calls.append(url)
        if url.startswith(AWS):
            raise RuntimeError("503")
        return b"ok"
    monkeypatch.setattr(ecmwf, "http_get", fake_get)
    failed = {AWS: 3}
    ecmwf.get_with_fallback([AWS, ECMWF], RUN, "wave", 6, "grib2", (0, 9), failed)
    assert not any(c.startswith(AWS) for c in calls)


def test_raises_when_every_mirror_fails(monkeypatch):
    def fake_get(url, byte_range=None, timeout=60.0):
        raise RuntimeError("down")
    monkeypatch.setattr(ecmwf, "http_get", fake_get)
    with pytest.raises(RuntimeError):
        ecmwf.get_with_fallback([AWS, ECMWF], RUN, "oper", 0, "index", None, {})
