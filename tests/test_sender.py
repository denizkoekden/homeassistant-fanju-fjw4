"""Tests for the UDP sender filter of the local listener."""

from __future__ import annotations

import importlib.util
import pathlib
import socket
import sys
import types

import pytest

_BASE = pathlib.Path(__file__).resolve().parents[1] / "custom_components" / "fanju_fjw4"


def _load_sender():
    pkg = types.ModuleType("_fjw4_sender")
    pkg.__path__ = [str(_BASE)]
    sys.modules["_fjw4_sender"] = pkg
    spec = importlib.util.spec_from_file_location(
        "_fjw4_sender.sender", _BASE / "sender.py"
    )
    mod = importlib.util.module_from_spec(spec)
    sys.modules["_fjw4_sender.sender"] = mod
    spec.loader.exec_module(mod)
    return mod


sender = _load_sender()
Sender = sender.Sender

STATION = "192.168.178.20"
CLOUD = "47.52.149.125"
OTHER = "192.168.178.66"


def test_configured_station_is_accepted():
    assert (
        sender.classify_sender(STATION, cloud_ip=CLOUD, station_ip=STATION)
        is Sender.STATION
    )


def test_other_sender_is_ignored_when_station_configured():
    assert (
        sender.classify_sender(OTHER, cloud_ip=CLOUD, station_ip=STATION)
        is Sender.IGNORE
    )


def test_cloud_reply_is_recognised():
    assert (
        sender.classify_sender(CLOUD, cloud_ip=CLOUD, station_ip=STATION)
        is Sender.CLOUD
    )
    assert (
        sender.classify_sender(CLOUD, cloud_ip=CLOUD, station_ip=None) is Sender.CLOUD
    )


def test_no_station_configured_accepts_any_non_cloud_sender():
    assert (
        sender.classify_sender(OTHER, cloud_ip=CLOUD, station_ip=None)
        is Sender.STATION
    )
    assert (
        sender.classify_sender(OTHER, cloud_ip=None, station_ip=None)
        is Sender.STATION
    )


def test_without_forwarding_the_cloud_address_is_not_special():
    # No cloud IP (forwarding off or unresolved): a datagram from that address
    # is just another non-station sender.
    assert (
        sender.classify_sender(CLOUD, cloud_ip=None, station_ip=STATION)
        is Sender.IGNORE
    )


@pytest.mark.parametrize("host", [None, "", "   "])
def test_blank_station_host_means_unconfigured(host):
    assert sender.resolve_station_ip(host) is None


def test_ip_literal_is_used_as_is():
    assert sender.resolve_station_ip(f" {STATION} ") == STATION


def test_hostname_is_resolved(monkeypatch):
    monkeypatch.setattr(
        socket, "gethostbyname", lambda host: STATION if host == "fjw4.lan" else None
    )
    assert sender.resolve_station_ip("fjw4.lan") == STATION


def test_unresolvable_hostname_raises(monkeypatch):
    def fail(host):
        raise socket.gaierror("nodename nor servname provided")

    monkeypatch.setattr(socket, "gethostbyname", fail)
    with pytest.raises(OSError):
        sender.resolve_station_ip("no-such-host.invalid")
