# 0.5.30-hw

When Telegram limits a status photo edit, the bot keeps the current post
and waits for Telegram's requested interval before the next photo or
caption edit. The regular status cycle then retries the edit. A confirmed
text post can still be converted using its existing message ID.

The release includes the v0.5.29-hw fix that keeps an existing confirmed
photo current when its destination and message ID match an unresolved
publication. The unresolved publication remains available for review.
