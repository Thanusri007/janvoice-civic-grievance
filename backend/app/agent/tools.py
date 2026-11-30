"""Deterministic local tools orchestrated by the JanVoice grievance agent."""

import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.agent.prompts import get_prompt
from app.config import CIVIC_CATEGORIES
from app.database.db import (
    get_grievance_by_reference,
    insert_grievance,
    save_session,
)
from app.speech.transcriber import speech_engine

CATEGORY_KEYWORDS: Dict[str, List[str]] = {
    "Drinking water": [
        "water", "drinking", "tap", "borewell", "pipeline", "tanker", "neeru", "neellu",
        "pani", "paani", "thanni", "vellam", "குடிநீர்", "నీరు", "మంచినీరు", "पानी", "വെള്ളം",
    ],
    "Roads and potholes": [
        "road", "pothole", "potholes", "highway", "street", "bridge", "sadak", "rasta",
        "rodd", "రోడ్డు", "గుంతలు", "सड़क", "சாலை", "റോഡ്",
    ],
    "Streetlights": [
        "streetlight", "street light", "lamp", "bulb", "dark", "pole light",
        "వీధి దీపం", "लाइट", "தெருவிளக்கு", "വഴിവിളക്ക്",
    ],
    "Electricity": [
        "electricity", "power", "current", "transformer", "outage", "voltage", "wire",
        "కరెంట్", "విద్యుత్", "बिजली", "மின்சாரம்", "വൈദ്യുതി",
    ],
    "Garbage and sanitation": [
        "garbage", "trash", "waste", "sanitation", "dustbin", "cleaning", "kachra",
        "చెత్త", "కचरा", "குப்பை", "മാലിന്യം",
    ],
    "Drainage": [
        "drain", "drainage", "sewage", "gutter", "overflow", "nala", "manhole",
        "డ్రైనేజీ", "नाला", "கழிவுநீர்", "ഓട",
    ],
    "Public infrastructure": [
        "school", "hospital", "clinic", "bus stand", "building", "park", "toilet",
        "పాఠశాల", "ఆసుపత్రి", "अस्पताल", "பள்ளி", "ആശുപത്രി",
    ],
}

INDIAN_STATES: List[str] = [
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh",
    "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka",
    "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram",
    "Nagaland", "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu",
    "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand", "West Bengal",
    "Delhi", "Puducherry", "Jammu and Kashmir", "Ladakh",
]

REQUIRED_FIELDS = ["complaint", "category", "state", "district", "village"]


def transcribe_audio(file_path: Path, language: Optional[str] = None) -> Dict[str, Any]:
    """Tool 1: Transcribe audio using the local faster-whisper engine."""
    return speech_engine.transcribe_file(file_path, language=language)


def classify_grievance(text: str) -> Tuple[Optional[str], List[str]]:
    """Tool 2: Classify civic grievance using local keyword rules without inventing."""
    lowered = text.lower()
    scores: Dict[str, int] = {}
    for category, keywords in CATEGORY_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw in lowered)
        if score > 0:
            scores[category] = score

    if not scores:
        return None, CIVIC_CATEGORIES

    sorted_cats = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    top_cat, top_score = sorted_cats[0]
    if len(sorted_cats) > 1 and sorted_cats[1][1] == top_score:
        # Ambiguous tie: ask user to choose
        return None, [c for c, _ in sorted_cats] + [
            c for c in CIVIC_CATEGORIES if c not in dict(sorted_cats)
        ]
    return top_cat, [top_cat] + [c for c in CIVIC_CATEGORIES if c != top_cat]


def extract_grievance_fields(text: str, draft: Dict[str, Any]) -> Dict[str, Any]:
    """Tool 3: Extract explicit location/category hints without fabricating data."""
    updated = dict(draft)
    lowered = text.lower()

    if not updated.get("state"):
        for state in INDIAN_STATES:
            if re.search(rf"\b{re.escape(state.lower())}\b", lowered):
                updated["state"] = state
                break

    return updated


def validate_grievance(draft: Dict[str, Any]) -> List[str]:
    """Tool 4: Return list of missing required fields."""
    missing = []
    for field in REQUIRED_FIELDS:
        val = draft.get(field)
        if not val or not str(val).strip():
            missing.append(field)
    return missing


def update_conversation_state(
    session_id: str,
    language: str,
    state: str,
    draft: Dict[str, Any],
    db_path: Optional[str] = None,
) -> None:
    """Tool 5: Persist session state and draft in SQLite."""
    save_session(session_id, language, state, draft, db_path=db_path)


def ask_next_question(language: str, missing_fields: List[str]) -> Tuple[str, str]:
    """Tool 6: Return (next_state, localized_question) for the first missing field."""
    if not missing_fields:
        return "AWAITING_CONFIRMATION", get_prompt(language, "review")

    next_field = missing_fields[0]
    mapping = {
        "complaint": ("COLLECTING_COMPLAINT", "ask_complaint"),
        "category": ("CLASSIFYING_CATEGORY", "ask_category"),
        "state": ("COLLECTING_STATE", "ask_state"),
        "district": ("COLLECTING_DISTRICT", "ask_district"),
        "village": ("COLLECTING_VILLAGE", "ask_village"),
    }
    state_name, prompt_key = mapping[next_field]
    return state_name, get_prompt(language, prompt_key)


def generate_summary(draft: Dict[str, Any]) -> Dict[str, Any]:
    """Tool 7: Build a clean structured summary of the grievance draft."""
    return {
        "complaint": draft.get("complaint", ""),
        "category": draft.get("category", ""),
        "state": draft.get("state", ""),
        "district": draft.get("district", ""),
        "village": draft.get("village", ""),
        "citizen_name": draft.get("citizen_name"),
        "department": draft.get("department"),
        "contact_number": draft.get("contact_number"),
    }


def save_confirmed_grievance(
    session_id: str,
    language: str,
    draft: Dict[str, Any],
    db_path: Optional[str] = None,
) -> Dict[str, Any]:
    """Tool 8: Generate a unique JanVoice reference ID and save to SQLite."""
    date_part = datetime.now(timezone.utc).strftime("%Y%m%d")
    random_part = uuid.uuid4().hex[:6].upper()
    reference_id = f"JV-{date_part}-{random_part}"
    payload = {
        "reference_id": reference_id,
        "session_id": session_id,
        "language": language,
        **generate_summary(draft),
    }
    return insert_grievance(payload, db_path=db_path)


def track_grievance(reference_id: str, db_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Tool 9: Retrieve a saved grievance by its reference ID."""
    return get_grievance_by_reference(reference_id, db_path=db_path)
