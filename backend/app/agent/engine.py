"""Stateful, deterministic civic grievance agent for JanVoice."""

import uuid
from typing import Any, Dict, List, Optional

from app.agent.prompts import get_prompt
from app.agent.tools import (
    ask_next_question,
    classify_grievance,
    extract_grievance_fields,
    save_confirmed_grievance,
    update_conversation_state,
    validate_grievance,
)
from app.config import CIVIC_CATEGORIES, SUPPORTED_LANGUAGES
from app.database.db import add_conversation_turn, get_session
from app.schemas.models import AgentTurnRequest, AgentTurnResponse, GrievanceDraft
from app.utils.errors import JanVoiceError


ALLOWED_DRAFT_FIELDS = {
    "complaint",
    "category",
    "state",
    "district",
    "village",
    "citizen_name",
    "department",
    "contact_number",
}


class GrievanceAgent:
    """Task-oriented civic grievance state machine."""

    def process_turn(
        self, req: AgentTurnRequest, db_path: Optional[str] = None
    ) -> AgentTurnResponse:
        language = req.language if req.language in SUPPORTED_LANGUAGES else "en"

        if req.action == "start":
            session_id = req.session_id or uuid.uuid4().hex
            draft: Dict[str, Any] = {}
            state = "COLLECTING_COMPLAINT"
            agent_msg = get_prompt(language, "welcome")
            update_conversation_state(session_id, language, state, draft, db_path=db_path)
            add_conversation_turn(session_id, "agent", agent_msg, state, db_path=db_path)
            return AgentTurnResponse(
                session_id=session_id,
                language=language,
                state=state,
                agent_message=agent_msg,
                draft=GrievanceDraft(**draft),
                missing_fields=validate_grievance(draft),
                suggested_categories=CIVIC_CATEGORIES,
                ready_for_confirmation=False,
            )

        if not req.session_id:
            raise JanVoiceError(
                error_code="AGENT_SESSION_NOT_FOUND",
                message="Session ID is required for continuing a conversation.",
                status_code=400,
                recoverable=True,
            )

        session = get_session(req.session_id, db_path=db_path)
        if not session:
            raise JanVoiceError(
                error_code="AGENT_SESSION_NOT_FOUND",
                message="Conversation session not found. Please start a new grievance.",
                status_code=404,
                recoverable=True,
            )

        session_id = session["session_id"]
        language = req.language if req.language in SUPPORTED_LANGUAGES else session["language"]
        state = session["state"]
        draft = dict(session["draft"])
        suggested_categories: List[str] = CIVIC_CATEGORIES

        if req.action == "update_field":
            if not req.field_name or req.field_name not in ALLOWED_DRAFT_FIELDS:
                raise JanVoiceError(
                    error_code="INVALID_FIELD",
                    message=f"Cannot update unknown field: {req.field_name}",
                    status_code=400,
                    recoverable=True,
                )
            value = (req.field_value or "").strip()
            draft[req.field_name] = value if value else None
            if req.field_name == "complaint" and value:
                cat, suggested = classify_grievance(value)
                suggested_categories = suggested
                if cat and not draft.get("category"):
                    draft["category"] = cat
            add_conversation_turn(
                session_id, "user", f"Updated {req.field_name}: {value}", state, db_path=db_path
            )

        elif req.action == "confirm":
            missing = validate_grievance(draft)
            if missing:
                next_state, question = ask_next_question(language, missing)
                update_conversation_state(session_id, language, next_state, draft, db_path=db_path)
                return AgentTurnResponse(
                    session_id=session_id,
                    language=language,
                    state=next_state,
                    agent_message=question,
                    draft=GrievanceDraft(**draft),
                    missing_fields=missing,
                    suggested_categories=suggested_categories,
                    ready_for_confirmation=False,
                )

            saved = save_confirmed_grievance(session_id, language, draft, db_path=db_path)
            state = "SAVED"
            agent_msg = get_prompt(language, "saved", reference_id=saved["reference_id"])
            update_conversation_state(session_id, language, state, draft, db_path=db_path)
            add_conversation_turn(session_id, "agent", agent_msg, state, db_path=db_path)
            return AgentTurnResponse(
                session_id=session_id,
                language=language,
                state=state,
                agent_message=agent_msg,
                draft=GrievanceDraft(**draft),
                missing_fields=[],
                suggested_categories=[],
                ready_for_confirmation=False,
                reference_id=saved["reference_id"],
                saved_grievance=saved,
            )

        else:
            # Normal conversational turn
            user_text = (req.user_input or "").strip()
            if not user_text:
                raise JanVoiceError(
                    error_code="EMPTY_USER_INPUT",
                    message="Please speak or type your response before continuing.",
                    status_code=400,
                    recoverable=True,
                )

            add_conversation_turn(session_id, "user", user_text, state, db_path=db_path)

            if state in ("STARTED", "COLLECTING_COMPLAINT"):
                draft["complaint"] = user_text
                draft = extract_grievance_fields(user_text, draft)
                cat, suggested_categories = classify_grievance(user_text)
                if cat:
                    draft["category"] = cat
            elif state == "CLASSIFYING_CATEGORY":
                cat, suggested_categories = classify_grievance(user_text)
                if cat:
                    draft["category"] = cat
                elif user_text in CIVIC_CATEGORIES:
                    draft["category"] = user_text
                else:
                    draft["category"] = user_text
            elif state == "COLLECTING_STATE":
                draft["state"] = user_text
            elif state == "COLLECTING_DISTRICT":
                draft["district"] = user_text
            elif state == "COLLECTING_VILLAGE":
                draft["village"] = user_text

        missing = validate_grievance(draft)
        next_state, agent_msg = ask_next_question(language, missing)
        update_conversation_state(session_id, language, next_state, draft, db_path=db_path)
        add_conversation_turn(session_id, "agent", agent_msg, next_state, db_path=db_path)

        return AgentTurnResponse(
            session_id=session_id,
            language=language,
            state=next_state,
            agent_message=agent_msg,
            draft=GrievanceDraft(**draft),
            missing_fields=missing,
            suggested_categories=suggested_categories,
            ready_for_confirmation=(len(missing) == 0),
        )


grievance_agent = GrievanceAgent()
