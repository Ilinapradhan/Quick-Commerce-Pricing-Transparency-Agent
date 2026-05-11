import urllib.parse
import re

TWITTER_LIMIT = 280

def _twitter_safe_text(text: str, limit: int = TWITTER_LIMIT) -> str:
    if not text:
        return ""

    # Extract "Main Line" and "Rant Text" parts from markdown-style input
    main_line_match = re.search(r"\*\*Main Line\*\*\s*(.+?)(?:\n|$)", text, re.DOTALL)
    rant_text_match = re.search(r"\*\*Rant Text\*\*\s*(.+)", text, re.DOTALL)

    main_line = (main_line_match.group(1).strip() if main_line_match else "").strip()
    rant_text = (rant_text_match.group(1).strip() if rant_text_match else "").strip()

    # Combine them, separated by a blank line
    t = f"{main_line}\n\n{rant_text}".strip()

    # Normalize spaces and newlines
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n{2,}", "\n\n", t).strip()

    if len(t) <= limit:
        return t

    # Try to preserve CTA tail
    cta_idx = t.lower().find("upload bills")
    cta_tail = ""
    if cta_idx != -1:
        cta_tail = t[cta_idx:].strip()
        if len(cta_tail) > 60:
            cta_tail = cta_tail[:60].rstrip()

    # Collect up to 5 hashtags
    tags = re.findall(r"#\w+", t)
    provider_order = ["#swiggy", "#zepto", "#blinkit", "#bigbasket", "#zomato"]
    tags_sorted = sorted(
        list(dict.fromkeys(tags)),
        key=lambda x: (x.lower() not in provider_order, tags.index(x))
    )[:5]
    tags_str = (" " + " ".join(tags_sorted)) if tags_sorted else ""

    # Calculate body limit
    reserve = len(cta_tail) + (1 if cta_tail else 0) + len(tags_str)
    body_limit = limit - reserve - 1
    if body_limit < 0:
        tags_str = ""
        reserve = len(cta_tail) + (1 if cta_tail else 0)
        body_limit = limit - reserve - 1
        if body_limit < 0:
            cta_tail = ""
            reserve = 0
            body_limit = limit - 1

    body = t[:body_limit].rstrip()
    out = body + "…"
    if cta_tail:
        out += " " + cta_tail
    if tags_str and len(out) + 1 + len(tags_str.strip()) <= limit:
        out += " " + tags_str.strip()

    return out[:limit] 

def generate_universal_links(text: str):
    safe = _twitter_safe_text(text or "")
    encoded = urllib.parse.quote(safe)
    links = {
        "Twitter": f"https://twitter.com/intent/tweet?text={encoded}",
    }
    return links
