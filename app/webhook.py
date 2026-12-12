import hashlib
import hmac


def webhook_credentials(bot_token: str) -> tuple[str, str]:
    """Create a stable, token-derived webhook path and Telegram secret."""
    key = bot_token.encode("utf-8")
    path_token = hmac.new(
        key, b"theweatheruz-webhook-path", hashlib.sha256
    ).hexdigest()[:32]
    secret = hmac.new(
        key, b"theweatheruz-webhook-secret", hashlib.sha256
    ).hexdigest()
    return f"/telegram/{path_token}", secret


def verify_webhook_secret(supplied: str, expected: str) -> bool:
    if not supplied or not expected:
        return False
    return hmac.compare_digest(supplied, expected)
