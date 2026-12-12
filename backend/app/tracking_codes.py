import secrets

# No I, O, 0, 1 — avoids transcription errors. ~78 billion combinations.
_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def generate_tracking_code() -> str:
    blocks = ["".join(secrets.choice(_ALPHABET) for _ in range(4)) for _ in range(3)]
    return "TRK-" + "-".join(blocks)
