"""Read the most recent outage notice from a configured public channel."""

from __future__ import annotations

import re
import time
from datetime import datetime
from html.parser import HTMLParser

import requests

CHANNEL_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]{4,31}")
POWER_NOTICE = re.compile(
    r"(?:🟢\ufe0f?\s+[0-9]{2}:[0-9]{2}\s+Світло (з['’ʼ]явилося)"
    r"|🔴\ufe0f?\s+[0-9]{2}:[0-9]{2}\s+Світло зникло)(?=\s|$)"
)
MAX_CHANNEL_BYTES = 512 * 1024


class ChannelPowerNotices(HTMLParser):
    """Collect the text and timestamp of each exact channel post."""

    def __init__(self, username: str) -> None:
        """Prepare to read posts from the configured username only."""

        super().__init__(convert_charrefs=True)
        self.prefix = f"{username}/"
        self.post = 0
        self.div_depth = 0
        self.text_depth = 0
        self.text: list[str] = []
        self.published = ""
        self.latest: tuple[int, bool, float | None] | None = None

    def handle_starttag(self, tag: str, attrs: list) -> None:
        """Track post boundaries, visible message text and publication time."""

        fields = dict(attrs)
        classes = fields.get("class", "").split()
        if tag == "div" and "tgme_widget_message" in classes:
            reference = fields.get("data-post", "")
            number = reference.removeprefix(self.prefix)
            if (
                reference.startswith(self.prefix)
                and number.isascii()
                and number.isdecimal()
            ):
                self.post = int(number)
                self.div_depth = 0
                self.text_depth = 0
                self.text.clear()
                self.published = ""
        if not self.post:
            return
        if tag == "div":
            self.div_depth += 1
            if "tgme_widget_message_text" in classes:
                self.text_depth = self.div_depth
        elif tag == "time":
            self.published = fields.get("datetime", "")
        elif tag == "br" and self.text_depth:
            self.text.append(" ")

    def handle_data(self, data: str) -> None:
        """Accept headline text only from the message body."""

        if self.text_depth:
            self.text.append(data)

    def handle_endtag(self, tag: str) -> None:
        """Finish a post when its outer wrapper closes."""

        if tag != "div" or not self.post:
            return
        if self.div_depth == self.text_depth:
            self.text_depth = 0
        self.div_depth -= 1
        if not self.div_depth:
            self.record_notice()
            self.post = 0

    def record_notice(self) -> None:
        """Remember the highest-ID valid power notification."""

        text = " ".join("".join(self.text).split())
        match = POWER_NOTICE.match(text)
        if not match or (self.latest and self.post <= self.latest[0]):
            return
        try:
            published = datetime.fromisoformat(self.published)
        except ValueError:
            published = None
        timestamp = (
            published.timestamp()
            if published is not None and published.tzinfo is not None
            else None
        )
        self.latest = self.post, bool(match[1]), timestamp


def read_power_recovery(username: str, outage_started: float) -> int | None:
    """Return a public recovery ID only for the current electrical outage."""

    if not CHANNEL_NAME.fullmatch(username):
        return None
    scanner = ChannelPowerNotices(username)
    url = f"https://t.me/s/{username}"
    deadline = time.monotonic() + 5
    document = bytearray()
    with requests.get(
        url, timeout=(2, 3), allow_redirects=False, stream=True
    ) as reply:
        if reply.status_code != 200:
            return None
        for chunk in reply.iter_content(16384):
            document.extend(chunk)
            if (
                len(document) > MAX_CHANNEL_BYTES
                or time.monotonic() > deadline
            ):
                return None
    scanner.feed(document.decode("utf-8", errors="replace"))
    if scanner.latest is None:
        return None
    number, recovered, published = scanner.latest
    if (
        recovered
        and published is not None
        and outage_started <= published <= time.time()
    ):
        return number
    return None
