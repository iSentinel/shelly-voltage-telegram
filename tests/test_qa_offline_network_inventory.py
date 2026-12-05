"""Test the read-only guest network inventory policy."""

import runpy
import unittest
from pathlib import Path

TOOL = runpy.run_path(
    str(
        Path(__file__).resolve().parents[1]
        / "scripts/qa-offline-network-inventory.py"
    )
)
LINK = {"ifname": "lo", "link_type": "loopback", "flags": ["LOOPBACK"]}
ROUTE = {"type": "local", "dev": "lo", "dst": "127.0.0.0/8"}


class OfflineInventoryTests(unittest.TestCase):
    """Reject ambiguous or non-loopback observations."""

    def test_only_loopback(self):
        TOOL["check_links"]([LINK])
        TOOL["check_routes"]([ROUTE], 4)
        TOOL["check_routes"]([{"type": "local", "dev": "lo", "dst": "::1"}], 6)
        TOOL["check_routes"]([], 6)

    def test_bad_links(self):
        for links in (
            [],
            [LINK, {"ifname": "eth0"}],
            [LINK | {"link_type": "ether"}],
            [LINK | {"flags": []}],
            {},
        ):
            with self.subTest(links=links), self.assertRaises(ValueError):
                TOOL["check_links"](links)

    def test_non_loopback_routes(self):
        for change in (
            {"dst": "default"},
            {"dst": "192.0.2.0/24"},
            {"dev": "eth0"},
            {"gateway": "127.0.0.1"},
            {"nexthops": []},
            {"nhid": 1},
            {"type": "unreachable"},
            {"dst": "::1"},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                TOOL["check_routes"]([ROUTE | change], 4)

    def test_bad_inventory(self):
        for routes in ({}, [None], [{"dev": "lo"}]):
            with self.subTest(routes=routes), self.assertRaises(ValueError):
                TOOL["check_routes"](routes, 4)
