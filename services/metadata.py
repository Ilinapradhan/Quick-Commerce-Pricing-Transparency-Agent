import uuid
import json
from datetime import datetime
from typing import List, Optional
from bson import ObjectId
from pymongo.errors import DuplicateKeyError
from google.adk.runners import Runner
from google.genai.types import Content, Part

from core.database import metadata_collection
from core.logging import logger
from agents.runners import extract_run
from utils.helpers import _extract_inner_json_from_raw

METADATA_EXTRACTION_PROMPT = """
You are a strict metadata extractor for shopping bills. Read ONLY the JSON I give you and return a single JSON with:

{
  "item_count": <number>,
  "total_price": <number>,
  "discount": <number>,
  "discount_type": "none"|"flat"|"percentage",
  "hidden_charges": {
    "platform_service": <number>,
    "delivery": <number>,
    "gst_tax": <number>,
    "surge": <number>,
    "membership": <number>,
    "small_cart": <number>,
    "handling_packaging": <number>,
    "rain_weather": <number>,
    "late_night": <number>,
    "cash_handling": <number>,
    "rounding_discrepancies": <number>,
    "mrp_inflation": <number>,
    "convenience": <number>
  }
}

IMPORTANT MAPPING HINTS:
- Totals may be under keys like: "Amount Payable", "AmountPayable", "total_bill.final_amount".
- Delivery charge: "Delivery Charge", "DeliveryCharge".
- Handling: "Handling & Other Charges", "HandlingAndOtherCharges" -> handling_packaging.
- Charity/Donation checkboxes -> convenience.
- Wallet settle/add-on (e.g., "Settle bbWallet balance") -> convenience.
- Missing field -> 0; if discount=0 then discount_type="none".
- Marketing "Total Savings" is NOT "discount".

Return ONLY the JSON object. No commentary.
"""

async def _run_and_drain_async(runner: Runner, user_id: str, session_id: str, content: Content, timeout_seconds: int = 120) -> str:
    # This was originally in app.py as a global helper, I'll keep it here for now or move to utils
    import asyncio
    import time
    from fastapi import HTTPException
    from google.adk.events.event import Event as ADKEvent
    
    out_lines = []
    async def _run_generator():
        async for event in runner.run_async(user_id=user_id, session_id=session_id, new_message=content):
            if isinstance(event, ADKEvent) and getattr(event, "content", None):
                for part in event.content.parts:
                    txt = getattr(part, "text", None)
                    if txt: out_lines.append(txt.strip())
    
    try:
        await asyncio.wait_for(_run_generator(), timeout=timeout_seconds)
        return "\n".join([l for l in out_lines if l]).strip()
    except asyncio.TimeoutError:
        raise HTTPException(status_code=504, detail=f"Agent processing timed out after {timeout_seconds} seconds")

async def extract_metadata_with_llm_direct(extraction_json: dict) -> dict:
    # Need session creation logic, maybe move _create_session to database.py or helpers.py
    # For now, I'll import it from database or implement a simple version
    from core.database import session_service
    from core.config import APP_NAME
    user_id, session_id = f"user_{uuid.uuid4().hex[:8]}", f"session_{uuid.uuid4().hex[:8]}"
    await session_service.create_session(app_name=APP_NAME, user_id=user_id, session_id=session_id)
    
    parts = [Part(text=METADATA_EXTRACTION_PROMPT.strip())]
    inner = _extract_inner_json_from_raw(extraction_json.get("raw", "")) if "raw" in extraction_json else None
    
    if inner:
        parts.append(Part(text="INNER_JSON:\n" + json.dumps(inner, ensure_ascii=False, indent=2)))
    parts.append(Part(text="EXTRACTION_JSON:\n" + json.dumps(extraction_json, ensure_ascii=False, indent=2)))
    
    try:
        response_text = await _run_and_drain_async(extract_run, user_id, session_id, Content(parts=parts), timeout_seconds=60)
        # Basic cleanup
        for fence in ["```json", "```"]:
            if response_text.startswith(fence): response_text = response_text[len(fence):]
            if response_text.endswith("```"): response_text = response_text[:-3]
        data = json.loads(response_text.strip())
    except Exception:
        logger.exception("LLM direct metadata parse failed")
        data = {}

    hidden_defaults = {k: 0.0 for k in ["platform_service", "delivery", "gst_tax", "surge", "membership", "small_cart", "handling_packaging", "rain_weather", "late_night", "cash_handling", "rounding_discrepancies", "mrp_inflation", "convenience"]}
    return {
        "item_count": int(data.get("item_count") or 0),
        "total_price": float(data.get("total_price") or 0.0),
        "discount": float(data.get("discount") or 0.0),
        "discount_type": data.get("discount_type") if data.get("discount_type") in ("none", "flat", "percentage") else ("flat" if data.get("discount") else "none"),
        "hidden_charges": {**hidden_defaults, **(data.get("hidden_charges") or {})}
    }

async def save_metadata_to_db(metadata: dict) -> bool:
    if metadata_collection is None: return False
    try:
        uid = metadata["userUpload_id"]
        if isinstance(uid, str) and ObjectId.is_valid(uid):
            metadata["userUpload_id"] = ObjectId(uid)
        await metadata_collection.update_one({"userUpload_id": metadata["userUpload_id"]}, {"$set": metadata}, upsert=True)
        return True
    except Exception:
        logger.exception("Failed to save metadata")
        return False

async def process_and_save_metadata(extraction_json: dict, userUpload_id: str, rant_text: str = ""):
    try:
        meta_llm = await extract_metadata_with_llm_direct(extraction_json)
        user_upload_oid = ObjectId(userUpload_id) if ObjectId.is_valid(userUpload_id) else userUpload_id
        metadata_doc = {
            "metadata_id": f"meta_{uuid.uuid4().hex}",
            "userUpload_id": user_upload_oid,
            "item_count": meta_llm["item_count"],
            "total_price": meta_llm["total_price"],
            "hidden_charges": meta_llm["hidden_charges"],
            "rant": rant_text or "",
            "currency": "INR", "currency_symbol": "₹",
            "discount": meta_llm["discount"],
            "discount_type": meta_llm["discount_type"],
            "created_at": datetime.utcnow().isoformat() + "Z"
        }
        await save_metadata_to_db(metadata_doc)
    except Exception:
        logger.exception(f"process_and_save_metadata fatal for {userUpload_id}")
