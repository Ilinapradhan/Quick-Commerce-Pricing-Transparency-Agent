import re
import urllib.parse
from typing import Dict
from core.logging import logger

def extract_main_line(text: str) -> str:
    """Extracts the Main Line from markdown, stopping before Rant Text section."""
    match = re.search(r"\*\*Main Line\*\*\s*\n(.*?)(?=\n\*\*Rant Text\*\*|\Z)", text, re.S)
    return match.group(1).strip() if match else ""

def extract_rant_text(formatted_text: str) -> str:
    """Extract only the rant text, removing markdown headers and code fences."""
    if not formatted_text:
        return ""
    
    text = re.sub(r'```[\w-]*\s*', '', formatted_text)
    text = re.sub(r'```', '', text)
    text = re.sub(r'markdown', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\*\*Rant Text\*\*\s*', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\*\*Main Line\*\*.*?(?=\n|$)', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\s+', ' ', text).strip()
    
    return text

def generate_long_share_links(original_rant_text: str, twitter_rant_text: str) -> Dict[str, str]:
    """Generate platform-specific LONG share links."""
    final_payload = (twitter_rant_text or "").strip()
    final_payload = re.sub(r"```[\w-]*\s*", "", final_payload)
    final_payload = re.sub(r"```", "", final_payload)
    final_payload = re.sub(r"\*\*Main Line\*\*\s*", "", final_payload, flags=re.IGNORECASE)
    final_payload = re.sub(r"\*\*Rant Text\*\*\s*", "", final_payload, flags=re.IGNORECASE)

    if not final_payload:
         logger.warning("Twitter rant agent produced an empty string. Using fallback.")
         CTA_LINE = "Upload bills on Checkitout @ ‪+91 93212 36115‬"
         final_payload = f"{CTA_LINE} #ScamAlert"

    encoded_twitter = urllib.parse.quote(final_payload)

    clean_original_rant = extract_rant_text(original_rant_text)
    main_line_original = extract_main_line(original_rant_text)
    
    encoded_reddit_title = urllib.parse.quote(main_line_original)
    encoded_reddit_body = urllib.parse.quote(clean_original_rant)
    
    return {
        "Twitter": f"https://twitter.com/intent/tweet?text={encoded_twitter}",
        "Reddit": f"https://old.reddit.com/submit?title={encoded_reddit_title}&text={encoded_reddit_body}"
    }
