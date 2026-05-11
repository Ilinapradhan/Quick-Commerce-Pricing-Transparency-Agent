import os
import re
import json
import asyncio
import httpx
from typing import Optional, List
from core.config import (
    AISENSY_URL, AISENSY_KEY, AISENSY_CAMPAIGN, 
    AISENSY_USERNAME, AISENSY_CC
)
from core.logging import logger

def sanitize_for_whatsapp(text: str) -> str:
    """Ensure text is WhatsApp-safe (no newlines, tabs, or 5+ consecutive spaces)."""
    if not text:
        return ""
    text = text.replace('\n', ' ').replace('\r', ' ').replace('\\n', ' ').replace('\\r', ' ')
    text = text.replace('\t', ' ').replace('\\t', ' ')
    text = re.sub(r' {5,}', '    ', text)
    text = re.sub(r' {2,4}', ' ', text)
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x84\x86-\x9f]', '', text)
    return text.strip()

def _chunk(text: str, size: int = 920, min_size: int = 100) -> list[str]:
    """Split text into chunks suitable for WhatsApp."""
    text = text.strip() if text else ""
    if not text:
        return [""]
    
    chunks = []
    current = ""
    sentences = re.split(r'(?<=[.!?])\s+', text)
    
    for s in sentences:
        if len(current) + len(s) > size and current:
            if len(current) >= min_size:
                chunks.append(current.strip())
                current = s
            else:
                words = current.split()
                if not words:
                    chunks.append(current.strip())
                    current = s
                    continue
                temp = ""
                for i, w in enumerate(words):
                    if len(temp) + len(w) + 1 > size:
                        chunks.append(temp.strip())
                        current = " ".join(words[i:]) + " " + s
                        break
                    temp += w + " "
                else:
                    chunks.append(temp.strip())
                    current = s
        else:
            current += s + " "
    
    if current.strip():
        chunks.append(current.strip())
    
    final_chunks = []
    for c in chunks:
        if len(c) <= size:
            final_chunks.append(c)
        else:
            words = c.split()
            temp = ""
            for w in words:
                if len(temp) + len(w) + 1 > size:
                    final_chunks.append(temp.strip())
                    temp = w + " "
                else:
                    temp += w + " "
            if temp.strip():
                final_chunks.append(temp.strip())
    return final_chunks or [""]

def _normalize_msisdn(number: str) -> str:
    """Normalize phone number to international format."""
    n = number.strip()
    if n.startswith("+"):
        return n
    if re.fullmatch(r"\d{8,13}", n):
        return f"{AISENSY_CC}{n}"
    return n

async def send_whatsapp_message(
    client: httpx.AsyncClient,
    message: str, 
    destination_number: str,
    campaign: Optional[str] = None, 
    user_name: Optional[str] = None,
    skip_chunking: bool = False
):
    """Send general WhatsApp message with optional chunking."""
    if not AISENSY_KEY:
        logger.warning("AISENSY_API_KEY missing; skipping WhatsApp send")
        return
    
    message = sanitize_for_whatsapp(message)[:1024]
    dest = _normalize_msisdn(destination_number)
    campaign = campaign or AISENSY_CAMPAIGN
    user_name = user_name or AISENSY_USERNAME
    
    try:
        parts = [message] if (skip_chunking or len(message) <= 920) else _chunk(message, 920)
        
        for idx, part in enumerate(parts, start=1):
            part = sanitize_for_whatsapp(part)
            payload = {
                "apiKey": AISENSY_KEY,
                "campaignName": campaign,
                "destination": dest,
                "userName": user_name,
                "templateParams": [part],
            }
            resp = await client.post(AISENSY_URL, json=payload)
            if resp.status_code != 200:
                logger.error(f"AiSensy msg non-200 ({resp.status_code}): {resp.text}")
            if idx < len(parts):
                await asyncio.sleep(0.15)
    except Exception:
        logger.exception("AiSensy client-level error")

async def send_consistency_whatsapp(client: httpx.AsyncClient, message: str, destination_number: str, user_name: Optional[str] = None):
    """Send consistency analysis via WhatsApp."""
    if not AISENSY_KEY:
        return
    
    message = sanitize_for_whatsapp(message)
    overall_status = ""
    detailed_findings = ""
    customer_impact = ""
    
    if "**Overall Status" in message:
        parts = message.split("**Overall Status", 1)
        if len(parts) > 1:
            remainder = parts[1]
            if "**Detailed Findings" in remainder:
                status_parts = remainder.split("**Detailed Findings", 1)
                overall_status = status_parts[0].strip().lstrip("**:").strip()
                remainder = status_parts[1]
                if "**Customer Impact" in remainder or "**Impact" in remainder:
                    findings_parts = remainder.split("**Customer Impact" if "**Customer Impact" in remainder else "**Impact", 1)
                    detailed_findings = findings_parts[0].strip().lstrip("**:").strip()
                    customer_impact = findings_parts[1].strip().lstrip("**:").strip() if len(findings_parts) > 1 else ""
                else:
                    detailed_findings = remainder.strip()
            else:
                overall_status = remainder.strip().lstrip("**:").strip()
    
    overall_status = sanitize_for_whatsapp(overall_status)[:1024] or "Status update"
    detailed_findings = sanitize_for_whatsapp(detailed_findings)[:1024] or "See details above"
    customer_impact = sanitize_for_whatsapp(customer_impact)[:1024] or "Review recommended"
    
    dest = _normalize_msisdn(destination_number)
    user_name = user_name or AISENSY_USERNAME
    
    payload = {
        "apiKey": AISENSY_KEY,
        "campaignName": "checkit_inconsistency_response_v2",
        "destination": dest,
        "userName": user_name,
        "templateParams": [overall_status, detailed_findings, customer_impact],
    }
    await client.post(AISENSY_URL, json=payload)

async def send_rant_whatsapp(client: httpx.AsyncClient, message: str, destination_number: str, user_name: Optional[str] = None):
    """Send rant via WhatsApp."""
    if not AISENSY_KEY:
        return

    raw = (message or "").strip()
    cleaned = re.sub(r"```[\w-]*\s*", "", raw)
    cleaned = re.sub(r"```", "", cleaned)
    
    MAIN_HDR = "**Main Line**"
    RANT_HDR = "**Rant Text**"

    def _section_after(hdr: str, text: str) -> str:
        i = text.find(hdr)
        if i == -1: return ""
        return text[i + len(hdr):].lstrip(" \t\r\n")

    after_main = _section_after(MAIN_HDR, cleaned)
    main_line = ""
    if after_main:
        for ln in after_main.splitlines():
            if ln.strip():
                main_line = ln.strip(); break

    after_rant = _section_after(RANT_HDR, cleaned)
    rant_text = ""
    if after_rant:
        stop_tokens = (MAIN_HDR, "Upload bills on Checkitout")
        end_idx = min([i for i in (after_rant.find(t) for t in stop_tokens) if i != -1], default=-1)
        rant_text = (after_rant[:end_idx] if end_idx != -1 else after_rant).strip()

    main_line = sanitize_for_whatsapp(main_line or cleaned.splitlines()[0][:150])[:1024]
    rant_text = sanitize_for_whatsapp(rant_text or cleaned)[:1024]

    dest = _normalize_msisdn(destination_number)
    user_name = user_name or AISENSY_USERNAME
    payload = {
        "apiKey": AISENSY_KEY,
        "campaignName": "checkit_rant_response_v2",
        "destination": dest,
        "userName": user_name,
        "templateParams": [main_line, rant_text],
    }
    await client.post(AISENSY_URL, json=payload)
