
import hashlib
import hmac
import re
import time


def verify_webhook_signature(
    secret,
    timestamp,
    signature,
    raw_body,
    tolerance=300
):
    if not all([secret, timestamp, signature, raw_body is not None]):
        return False

    if not isinstance(secret, str):
        return False

    if not isinstance(timestamp, str):
        return False

    if not isinstance(signature, str):
        return False

    if not isinstance(raw_body, bytes):
        return False

    try:
        request_time = int(timestamp)
    except (TypeError, ValueError):
        return False

    current_time = int(time.time())

    # Reject expired or future timestamps
    if abs(current_time - request_time) > tolerance:
        return False

    # Validate signature format
    if not re.fullmatch(r"sha256=[a-fA-F0-9]{64}", signature):
        return False

    received_signature = signature[7:].lower()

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
