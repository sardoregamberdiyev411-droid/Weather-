from pathlib import Path


def test_bot_never_sends_telegram_location_pins():
    source = (Path(__file__).parents[1] / "app" / "main.py").read_text(
        encoding="utf-8"
    )
    assert "send_location(" not in source
    assert "https://www.google.com/maps?q=" in source
