from app.webhook import verify_webhook_secret, webhook_credentials


def test_webhook_credentials_are_stable_and_token_specific():
    path_a, secret_a = webhook_credentials("token-a")
    path_a_again, secret_a_again = webhook_credentials("token-a")
    path_b, secret_b = webhook_credentials("token-b")

    assert path_a.startswith("/telegram/")
    assert path_a == path_a_again
    assert secret_a == secret_a_again
    assert path_a != path_b
    assert secret_a != secret_b


def test_webhook_secret_verification():
    _, secret = webhook_credentials("test-token")

    assert verify_webhook_secret(secret, secret)
    assert not verify_webhook_secret("wrong-secret", secret)
    assert not verify_webhook_secret("", secret)
    assert not verify_webhook_secret(secret, "")
