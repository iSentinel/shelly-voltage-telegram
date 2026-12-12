"""Check the Telegram power notice parser without network access."""

from unittest import TestCase
from unittest.mock import Mock, patch

from telegram_power_notice import read_power_recovery


def post(
    number: int, text: str, stamp: str, username: str = "public_power"
) -> str:
    """Return the parts of the public widget that represent one post."""

    return (
        f'<div class="tgme_widget_message" data-post="{username}/{number}">'
        f'<div class="tgme_widget_message_text">{text}<br>Наступне:</div>'
        f'<time datetime="{stamp}">16:35</time></div>'
    )


class PublicPowerNoticeTests(TestCase):
    """Only a current, correctly ordered power restoration permits a send."""

    def read_notice(self, fragment: str, after: float = 1800) -> int | None:
        """Read from a mocked Telegram response at a fixed clock time."""

        reply = Mock(status_code=200)
        reply.iter_content.return_value = [fragment.encode()]
        with (
            patch("telegram_power_notice.requests.get") as get,
            patch("telegram_power_notice.time.time", return_value=5400),
        ):
            get.return_value.__enter__.return_value = reply
            return read_power_recovery("public_power", after)

    def test_recovery_ignores_unrelated_channel_and_card(self) -> None:
        """The exact channel recovery remains the latest relevant notice."""

        stamp = "1970-01-01T01:00:00+00:00"
        restored = "🟢 <b>03:00</b> Світло з&#39;явилося"
        contents = post(1836, restored, stamp)
        contents += post(1837, "Картка напруги", stamp)
        contents += post(1838, restored, stamp, "other_channel")
        self.assertEqual(self.read_notice(contents), 1836)

    def test_new_loss_or_invalid_date_blocks_prior_notice(self) -> None:
        """Do not accept a recovery after a newer interruption or bad date."""

        stamp = "1970-01-01T01:00:00+00:00"
        contents = post(1836, "🟢 03:00 Світло з’явилося", stamp)
        for text, date in (
            ("🔴 03:01 Світло зникло", stamp),
            ("🟢 03:01 Світло з’явилося", "invalid"),
        ):
            with self.subTest(text=text):
                self.assertIsNone(
                    self.read_notice(contents + post(1837, text, date))
                )
        self.assertIsNone(self.read_notice(contents, after=3700))
