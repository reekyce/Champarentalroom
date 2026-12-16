
import hashlib
import hmac
import time


def verify_webhook_signature(
    secret,
    timestamp,
    signature,
    raw_body,
    tolerance=300
):
    if not secret or not timestamp or not signature:
        return False

    try:
        request_time = int(timestamp)
    except (TypeError, ValueError):
        return False

    current_time = int(time.time())

    # Reject old or future timestamps
    if abs(current_time - request_time) > tolerance:
        return False

    # Expected signature format: sha256=<hex digest>
    if not signature.startswith("sha256="):
        return False

    received_signature = signature[7:]

    signed_payload = (
        timestamp.encode("utf-8")
        + b"."
        + raw_body
    )

    expected_signature = hmac.new(
        secret.encode("utf-8"),
        signed_payload,
        hashlib.sha256
    ).hexdigest()

    return hmac.compare_digest(
        expected_signature,
        received_signature
    )
