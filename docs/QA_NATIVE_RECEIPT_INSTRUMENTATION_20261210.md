# Native receipt instrumentation — next signed release

Status: design only; not an authorization, implementation or release.

## Release boundary

The published v0.5.29-hw pair remains immutable. The QA branch contains
an HTTP consistency correction not present in that pair. Instrumentation
and correction must be built from one reviewed source commit and published
under a distinct version after source/OCI signatures and attestations pass.
A version number is not reserved by this document.

## Native receipt requirements

Capture the exact bytes used for multipart upload and their SHA256 at the
transport boundary, then validate HTTP 200, strict JSON boolean success,
the returned existing message, chat, photo and caption. An HTTP failure,
no-op, text/caption fallback or successful new post cannot generate a fresh
media-edit receipt. Telegram may transcode uploaded PNGs; the digest is
of the uploaded bytes, not a claim about Telegram's stored rendition.

Bind receipt to a fresh per-attempt nonce, a candidate instance identity,
the supervisor invocation and a bounded monotonic interval on the same
clock domain. Establish the supervisor-to-container link independently
from the application-supplied values. Never infer delivery from a generic
last-success timestamp or from an old public-post observation.

Keep raw chat, token, file ID, response JSON, caption and HMAC key out of
logs, metrics and public health endpoints. Use an opaque keyed chat
binding in a private bounded record and a protected observer channel.
Do not alter stored pending intents or post a new message to obtain proof.
Receipt failure must not silently grant acceptance or trigger automatic
retry, replacement, rollback or intent clearance.

## Qualification

- Unit tests: valid edit, wrong target, wrong caption, invalid HTTP/JSON,
  no-op, fallback, stale/replayed receipt, concurrent edits, byte drift,
  absent observer and redaction.
- Network-disabled container: real renderer, actual app transport with
  synthetic replies, independently captured uploaded bytes and receipt.
- Isolated runtime: actual Docker image ID, container ID and supervisor
  invocation; verify receipt belongs to one observed attempt.
- Real history and metadata comparison, independent sole-writer proof,
  readiness and signed pair verification remain mandatory.
- Separate owner-authorized production cutover and actual delivery
  acceptance; message 1807 evidence cannot close incident 1819.

No production installation, version/tag change or Telegram action follows
from this design.
