import json
import re

def _sse(event: str, payload: dict) -> bytes:
    """Create Server-Sent Event formatted message"""
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n".encode("utf-8")

def _guess_mime(first_bytes: bytes) -> str:
    """Guess MIME type from file header"""
    if first_bytes.startswith(b"\x89PNG"): 
        return "image/png"
    if first_bytes.startswith(b"\xff\xd8\xff"): 
        return "image/jpeg"
    if first_bytes[:12].lower().find(b"webp") >= 0: 
        return "image/webp"
    if first_bytes.startswith(b"II*\x00") or first_bytes.startswith(b"MM\x00*"): 
        return "image/tiff"
    return "image/jpeg"

def calculate_tokens(text: str) -> int:
    """Simple token counter (word-based)"""
    if not text:
        return 0
    return len(text.split())

def _extract_inner_json_from_raw(raw: str) -> dict:
    """Extract JSON from markdown code fences"""
    if not isinstance(raw, str):
        return None
    
    # Try ```json fence
    m = re.search(r"```json\s*(\{.*?\})\s*```", raw, re.DOTALL | re.IGNORECASE)
    if m:
        try: 
            return json.loads(m.group(1))
        except Exception: 
            pass
    
    # Try generic fence
    m = re.search(r"```[\w-]*\s*(\{.*?\})\s*```", raw, re.DOTALL)
    if m:
        try: 
            return json.loads(m.group(1))
        except Exception: 
            pass
    
    # Try raw JSON
    m = re.search(r"(\{.*\})", raw, re.DOTALL)
    if m:
        try: 
            return json.loads(m.group(1))
        except Exception: 
            pass
    
    return None
