from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Body, Depends, HTTPException, Response

from app.api.deps import get_current_user
from app.domain.models import (
    AskRequest, BrainAnswer, BrainBrief, BrainDecisionIn, BrainEvidenceFactIn, BrainWriteOut,
)
from app.infrastructure.db.models import User
from app.infrastructure.graph.company_brain import find_document, record_decision, upsert_fact
from app.infrastructure.graph.relate_client import GraphUnavailable
from app.services.brain_agent import answer, brief

router = APIRouter(prefix="/api/brain", tags=["brain"])


def _unavailable() -> HTTPException:
    return HTTPException(status_code=503, detail="The Relate graph store is not available. Company Brain cannot answer without the graph.")


@router.get("/brief", response_model=BrainBrief)
async def company_brief(_user: User = Depends(get_current_user)):
    try:
        payload = await brief()
    except GraphUnavailable:
        raise _unavailable() from None
    return BrainBrief(**payload)


@router.post("/ask", response_model=BrainAnswer)
async def ask(payload: AskRequest, user: User = Depends(get_current_user)):
    try:
        result = await answer(payload.question, actor_id=user.id, actor_name=user.name)
    except GraphUnavailable:
        raise _unavailable() from None
    if result is None:
        result = {
            "answer": "Name a person, team, project, document, decision, mine, issue, or ticket that is already in the company graph.",
            "intent": "none",
            "tool": "none",
            "path": [],
            "sources": [],
            "cypher": "",
            "remembered": [],
        }
    return BrainAnswer(**result)


async def _write_decision(payload: BrainDecisionIn) -> BrainWriteOut:
    decision_id = f"dec-{uuid4().hex[:8]}"
    title = payload.title.strip()
    try:
        await record_decision(
            decision_id=decision_id,
            title=title,
            summary=payload.summary.strip(),
            decided_on=datetime.now(timezone.utc).date().isoformat(),
            decided_by=payload.decided_by.strip(),
            based_on=payload.based_on.strip(),
            affects=payload.affects.strip(),
        )
    except GraphUnavailable:
        raise _unavailable() from None
    return BrainWriteOut(id=decision_id, kind="Decision", title=title, links=["DECIDED_BY", "BASED_ON", "AFFECTS"])


async def _write_fact(payload: BrainEvidenceFactIn) -> BrainWriteOut:
    statement = payload.statement.strip()
    try:
        document = await find_document(payload.document.strip())
        if document is None:
            raise HTTPException(
                status_code=404,
                detail=f"No Document '{payload.document.strip()}' in the graph. A Fact must be extracted from an existing Document.",
            )
        fact_id = f"fact-{uuid4().hex[:8]}"
        await upsert_fact(
            fact_id=fact_id,
            statement=statement,
            document_id=document["id"],
            document_name=document["name"],
            confidence=payload.confidence,
            page_ref=payload.page_ref,
            extracted_at=datetime.now(timezone.utc).isoformat(),
        )
    except GraphUnavailable:
        raise _unavailable() from None
    return BrainWriteOut(id=fact_id, kind="Fact", title=statement[:80], links=["EXTRACTED_FROM"])


@router.post("/decisions", status_code=201, response_model=BrainWriteOut)
async def add_decision(payload: BrainDecisionIn, _user: User = Depends(get_current_user)):
    """Record a Decision with DECIDED_BY, BASED_ON and AFFECTS relationships."""
    return await _write_decision(payload)


@router.post("/facts", status_code=201, response_model=BrainWriteOut)
async def add_fact(
    response: Response,
    payload: BrainEvidenceFactIn | BrainDecisionIn = Body(...),
    _user: User = Depends(get_current_user),
):
    """Record a Fact (statement, document, confidence, pageRef) EXTRACTED_FROM an existing Document.

    Backward compatibility: a body shaped like a decision (title, summary, decidedBy, basedOn,
    affects) is still accepted and recorded as a Decision, as this endpoint did before
    POST /api/brain/decisions existed. Such responses carry a Deprecation header.
    """
    if isinstance(payload, BrainEvidenceFactIn):
        return await _write_fact(payload)
    response.headers["Deprecation"] = "true"
    response.headers["Link"] = '</api/brain/decisions>; rel="successor-version"'
    return await _write_decision(payload)
