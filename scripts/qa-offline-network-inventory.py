#!/usr/bin/env python3
"""Check captured iproute2 JSON for a loopback-only QA guest."""

import argparse
import ipaddress
import json
from pathlib import Path


def check_links(links):
    """Require one actual loopback interface, not a sysfs listing."""
    if not isinstance(links, list) or len(links) != 1:
        raise ValueError("unexpected link inventory")
    link = links[0]
    if (
        not isinstance(link, dict)
        or link.get("ifname") != "lo"
        or link.get("link_type") != "loopback"
        or "LOOPBACK" not in link.get("flags", [])
    ):
        raise ValueError("loopback link required")


def check_routes(routes, version):
    """Reject default, non-loopback or gateway routes in any table."""
    if not isinstance(routes, list):
        raise ValueError("unexpected route inventory")
    for route in routes:
        if (
            not isinstance(route, dict)
            or route.get("dev") != "lo"
            or route.get("type") not in ("local", "broadcast", "unicast")
            or any(
                k in route
                for k in ("gateway", "via", "nexthops", "nhid", "encap")
            )
        ):
            raise ValueError("non-loopback route")
        net = ipaddress.ip_network(route.get("dst", ""), strict=False)
        loopback = ipaddress.ip_network(
            "127.0.0.0/8" if version == 4 else "::1/128"
        )
        if net.version != version or not net.subnet_of(loopback):
            raise ValueError("non-loopback destination")


def main():
    """Evaluate local captures only; never touch guest networking."""
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("links", "ipv4", "ipv6"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    try:
        check_links(json.loads(args.links.read_text()))
        check_routes(json.loads(args.ipv4.read_text()), 4)
        check_routes(json.loads(args.ipv6.read_text()), 6)
    except (OSError, ValueError, TypeError, AttributeError):
        parser.exit(1, "OFFLINE_NETWORK_INVENTORY=FAIL\n")
    print("OFFLINE_NETWORK_INVENTORY=PASS (captured inventory only)")


if __name__ == "__main__":
    main()
