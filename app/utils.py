import hashlib
import json
import logging
import time
import uuid
from typing import Any

logger = logging.getLogger("mlops_nlp")

def new_request_id() -> str:
    return uuid.uuid4().hex

def now_ms() -> int:
    return int(time.time() * 1000)

def json_dumps(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), sort_keys=True)

def hash_text(text: str) -> str:
    h = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return h

def summarize_text(text: str, head: int = 80) -> str:
    t = text.strip().replace("\n", " ")
    return (t[:head] + "…") if len(t) > head else t
