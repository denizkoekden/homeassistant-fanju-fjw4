"""Decide where a datagram on the local UDP listener came from.

The listener on UDP 10000 receives two kinds of traffic: the station's own
uploads and, in hybrid operation, the vendor cloud's replies to the uploads we
relayed. Anything else on the network can send to that port too, so when the
station's address is known, datagrams from any other address are dropped:
otherwise another device could feed made-up readings into the sensors and
become the target of the cloud's replies.
"""

from __future__ import annotations

from enum import Enum
import ipaddress
import socket


class Sender(Enum):
    """Classification of a datagram's source address."""

    CLOUD = "cloud"
    STATION = "station"
    IGNORE = "ignore"


def classify_sender(
    sender_ip: str, *, cloud_ip: str | None, station_ip: str | None
) -> Sender:
    """Classify a datagram by its source IP.

    ``station_ip`` is the station's resolved address, or ``None`` when no
    station host is configured (or it could not be resolved); in that case
    every non-cloud sender is treated as the station, as before.
    """
    if cloud_ip and sender_ip == cloud_ip:
        return Sender.CLOUD
    if station_ip is None or sender_ip == station_ip:
        return Sender.STATION
    return Sender.IGNORE


def resolve_station_ip(host: str | None) -> str | None:
    """Return the IPv4 address for a configured station host.

    Returns ``None`` when no host is configured (``None`` or blank). An IP
    literal is returned as-is; a hostname is resolved, which blocks, so call
    this from an executor. Raises ``OSError`` if a hostname cannot be resolved.
    """
    host = (host or "").strip()
    if not host:
        return None
    try:
        return str(ipaddress.ip_address(host))
    except ValueError:
        return socket.gethostbyname(host)
