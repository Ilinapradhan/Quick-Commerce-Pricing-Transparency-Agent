import json
import uuid
import asyncio
import httpx
from typing import List, Optional
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Request
from fastapi.responses import StreamingResponse, JSONResponse, RedirectResponse
from google.genai.types import Content, Part, Blob

from core.config import (
    APP_NAME, EXTRACTION_TIMEOUT, CONSISTENCY_TIMEOUT, RANT_TIMEOUT, RANT_THRESHOLD_INR
)
from core.database import session_service, mongo_client, metadata_collection, links_collection
from core.logging import logger
from agents.runners import (
    extract_run, consist_run, rant_run, rant_twitter_run,
    classifier_run, damage_run, product_rant_run
)
from services.metadata import process_and_save_metadata, _run_and_drain_async
from services.whatsapp import (
    send_consistency_whatsapp, send_rant_whatsapp, send_whatsapp_message, sanitize_for_whatsapp
)
from services.shortener import _shorten_link
from utils.helpers import _sse, _guess_mime, calculate_tokens, _extract_inner_json_from_raw
from utils.share_links import generate_long_share_links

router = APIRouter()

async def _create_session(user_id: Optional[str] = None) -> tuple[str, str]:
    user_id = user_id or f"user_{uuid.uuid4().hex[:8]}"
    session_id = f"session_{uuid.uuid4().hex[:8]}"
    await session_service.create_session(app_name=APP_NAME, user_id=user_id, session_id=session_id)
    return user_id, session_id

def _parse_customer_impact(consistency_text: str) -> tuple[float, bool]:
    import re
    if not consistency_text: return 0.0, False
    match = re.search(r'\*\*Customer Impact\*\*[:\s]*(.*?)(?:\n|$)', consistency_text, re.IGNORECASE)
    if not match: return 0.0, False
    impact_line = match.group(1).strip()
    
    savings_match = re.search(r'[Cc]ustomer\s+saved\s+₹\s*([\d,]+\.?\d*)', impact_line)
    if savings_match: return -float(savings_match.group(1).replace(',', '')), True
    
    overcharge_match = re.search(r'[Oo]vercharged\s+by\s+₹\s*([\d,]+\.?\d*)', impact_line)
    if overcharge_match: return float(overcharge_match.group(1).replace(',', '')), False
    
    amt_match = re.search(r'₹\s*([\d,]+\.?\d*)', impact_line)
    if amt_match:
        amount = float(amt_match.group(1).replace(',', ''))
        return (0.0, False) if re.search(r'\b(no|not|none)\b', impact_line, re.IGNORECASE) else (amount, False)
    return 0.0, False

def _build_appreciation_message(consistency_text: str, savings_amount: float) -> str:
    if savings_amount > 0:
        return f"🎉 Great news! Your bill actually shows a savings of ₹{savings_amount:.2f}. Looks like you got a good deal this time! Keep uploading your bills on Checkitout @ ‪+91 93212 36115‬ to stay on top of every charge."
    return "✅ Your bill looks clean! No hidden charges or inconsistencies were detected. Great job picking a transparent order this time! Keep uploading your bills on Checkitout @ ‪+91 93212 36115‬ to keep platforms honest."

@router.get("/")
def root():
    return {"service": "Checkit API", "version": "2.0.0", "status": "operational"}

@router.get("/health")
def health():
    return {
        "ok": True,
        "adk_initialized": all([extract_run, consist_run, rant_run, rant_twitter_run, classifier_run, damage_run, product_rant_run]),
        "redis_session": session_service is not None,
        "mongodb": metadata_collection is not None
    }

@router.post("/checkit-analyze-stream")
async def analyze_stream(
    request: Request,
    userUpload_id: str = Form(...),
    number: str = Form(...),
    files: List[UploadFile] = File(...),
):
    client = request.app.state.httpx_client
    images_bytes = []
    for f in files:
        blob = await f.read()
        if blob: images_bytes.append(blob)
    
    if not images_bytes: raise HTTPException(status_code=400, detail="No files provided")

    async def _gen():
        extraction_data = None
        try:
            # Step 0: Classification
            c_user, c_sess = await _create_session()
            c_parts = [Part(text="Classify this image.")]
            for b in images_bytes: c_parts.append(Part(inline_data=Blob(data=b, mime_type=_guess_mime(b[:32]))))
            classify_text = await _run_and_drain_async(classifier_run, c_user, c_sess, Content(parts=c_parts), timeout_seconds=30)
            
            image_type = "bill"
            try:
                classify_json = _extract_inner_json_from_raw(classify_text) or json.loads(classify_text)
                image_type = classify_json.get("type", "bill")
            except: pass
            
            yield _sse("classification", {"type": image_type})

            if image_type == "product":
                # Product Pipeline
                d_user, d_sess = await _create_session()
                d_parts = [Part(text="Inspect this product image for damage.")]
                for b in images_bytes: d_parts.append(Part(inline_data=Blob(data=b, mime_type=_guess_mime(b[:32]))))
                damage_text = await _run_and_drain_async(damage_run, d_user, d_sess, Content(parts=d_parts), timeout_seconds=EXTRACTION_TIMEOUT)
                
                is_damaged = "damage found" in damage_text.lower() or "⚠️" in damage_text
                yield _sse("damage", {"damaged": is_damaged, "agent_response": damage_text})
                
                if is_damaged:
                    pr_user, pr_sess = await _create_session()
                    p_rant = await _run_and_drain_async(product_rant_run, pr_user, pr_sess, Content(parts=[Part(text=f"Generate rant for: {damage_text}")]), timeout_seconds=RANT_TIMEOUT)
                    asyncio.create_task(send_rant_whatsapp(client, p_rant, destination_number=number))
                    yield _sse("rant", {"number": number, "agent_response": p_rant})
                    
                    links = generate_long_share_links(p_rant, p_rant)
                    short_links = {"Twitter": await _shorten_link(links.get("Twitter")), "Reddit": await _shorten_link(links.get("Reddit"))}
                    yield _sse("links", {"links": {k: v for k, v in short_links.items() if v}})
                
                yield _sse("done", {"ok": True})
                return

            # Bill Pipeline
            e_user, e_sess = await _create_session()
            e_parts = [Part(text="Extract bill info.")]
            for b in images_bytes: e_parts.append(Part(inline_data=Blob(data=b, mime_type=_guess_mime(b[:32]))))
            extraction_text = await _run_and_drain_async(extract_run, e_user, e_sess, Content(parts=e_parts), timeout_seconds=EXTRACTION_TIMEOUT)
            
            try: extraction_data = json.loads(extraction_text)
            except: extraction_data = {"raw": extraction_text}
            yield _sse("extraction", {"status": "complete", "data": extraction_data})

            # Consistency
            con_user, con_sess = await _create_session()
            consistency_text = await _run_and_drain_async(consist_run, con_user, con_sess, Content(parts=[Part(text=f"Analyze: {json.dumps(extraction_data)}")]), timeout_seconds=CONSISTENCY_TIMEOUT)
            asyncio.create_task(send_consistency_whatsapp(client, consistency_text, destination_number=number))
            yield _sse("consistency", {"number": number, "agent_response": consistency_text})

            overcharge, is_discount = _parse_customer_impact(consistency_text)
            if is_discount or overcharge <= 0:
                app_msg = _build_appreciation_message(consistency_text, abs(overcharge) if is_discount else 0.0)
                asyncio.create_task(send_whatsapp_message(client, app_msg, destination_number=number))
                yield _sse("appreciation", {"number": number, "agent_response": app_msg})
            elif overcharge <= RANT_THRESHOLD_INR:
                minor_msg = f"ℹ️ Minor discrepancy of ₹{overcharge:.2f} found. Too small to rant about!"
                asyncio.create_task(send_whatsapp_message(client, minor_msg, destination_number=number))
                yield _sse("minor_issue", {"number": number, "overcharge": overcharge, "agent_response": minor_msg})
            else:
                # Full Rant
                r_user, r_sess = await _create_session()
                rant_text = await _run_and_drain_async(rant_run, r_user, r_sess, Content(parts=[Part(text=f"Rant for: {consistency_text}")]), timeout_seconds=RANT_TIMEOUT)
                asyncio.create_task(send_rant_whatsapp(client, rant_text, destination_number=number))
                yield _sse("rant", {"number": number, "agent_response": rant_text})

                tr_user, tr_sess = await _create_session()
                t_rant = await _run_and_drain_async(rant_twitter_run, tr_user, tr_sess, Content(parts=[Part(text=f"Twitter rant for: {consistency_text}")]), timeout_seconds=RANT_TIMEOUT)
                
                links = generate_long_share_links(rant_text, t_rant)
                short_links = {"Twitter": await _shorten_link(links.get("Twitter")), "Reddit": await _shorten_link(links.get("Reddit"))}
                yield _sse("links", {"links": {k: v for k, v in short_links.items() if v}})
                
                # Background tasks for WhatsApp links
                for platform, url in short_links.items():
                    if url: asyncio.create_task(send_whatsapp_message(client, f"Share on {platform}:\n{url}", destination_number=number, skip_chunking=True))

            yield _sse("done", {"ok": True})
            if extraction_data:
                asyncio.create_task(process_and_save_metadata(extraction_data, userUpload_id, locals().get('rant_text', "")))

        except Exception as e:
            logger.exception("Stream error")
            yield _sse("error", {"error": str(e)})

    return StreamingResponse(_gen(), media_type="text/event-stream")

@router.get("/r/{short_code}")
async def handle_redirect(short_code: str):
    link_doc = await links_collection.find_one({"_id": short_code})
    if link_doc and link_doc.get("long_url"):
        return RedirectResponse(url=link_doc.get("long_url"), status_code=302)
    raise HTTPException(status_code=404, detail="Link not found")
