
# utils/validators.py  —  create this new file
import re

MAX_MESSAGE_LEN = 2000
MAX_USERNAME_LEN = 30

def sanitise_text(text: str) -> str:
    """Strip HTML tags and limit length."""
    # remove any HTML tags
    clean = re.sub(r'<[^>]+>', '', text)
    # strip leading/trailing whitespace
    clean = clean.strip()
    # enforce max length
    return clean[:MAX_MESSAGE_LEN]

def validate_message(data: dict) -> tuple[bool, str]:
    """Returns (is_valid, error_message)."""
    if not data.get("room_id"):
        return False, "room_id is required"
    if not data.get("text", "").strip():
        return False, "message cannot be empty"
    if len(data["text"]) > MAX_MESSAGE_LEN:
        return False, f"message too long (max {MAX_MESSAGE_LEN} chars)"
    return True, ""