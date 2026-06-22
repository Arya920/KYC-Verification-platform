import asyncio
import json
import logging
from datetime import datetime
from contextlib import asynccontextmanager
from typing import List, Dict, Any, Optional

from fastapi import FastAPI, Request, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles

from backend.database import init_db, list_cases, get_case, save_case
from backend.models import (
    CustomerSubmission, KYCCase, CaseStatus, KYCDecision, 
    ReviewDecisionRequest, AnalyticsSummary, SSEEvent, SSEEventType
)
from backend.orchestrator import OrchestratorAgent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Global State & Lifespan
# ---------------------------------------------------------------------------

# Active SSE connections. case_id -> queue
active_connections: Dict[str, List[asyncio.Queue]] = {}

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Initializing database...")
    await init_db()
    yield
    # Shutdown
    logger.info("Shutting down...")

app = FastAPI(title="Agentic KYC Platform", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# SSE Callback for Orchestrator
# ---------------------------------------------------------------------------

async def sse_callback(
    event_type: str | SSEEventType,
    case_id: str,
    agent_id: Optional[str],
    data: Any,
):
    """Callback passed to agents to stream updates."""
    if isinstance(event_type, SSEEventType):
        normalized_event_type = event_type
    else:
        try:
            # Accept the serialized value used on the wire (for example,
            # "agent_start").
            normalized_event_type = SSEEventType(event_type)
        except ValueError:
            try:
                # Agents historically emitted member names (for example,
                # "AGENT_START"), so support those as well.
                normalized_event_type = SSEEventType[event_type]
            except KeyError as exc:
                raise ValueError(f"Unknown SSE event type: {event_type}") from exc

    event = SSEEvent(
        event=normalized_event_type,
        case_id=case_id,
        agent_id=agent_id,
        data=data
    )
    
    # Push to all connected clients for this case
    if case_id in active_connections:
        for queue in active_connections[case_id]:
            await queue.put(event)

# ---------------------------------------------------------------------------
# Background Task
# ---------------------------------------------------------------------------

async def run_kyc_pipeline(case: KYCCase):
    """Background task to run the agentic pipeline."""
    orchestrator = OrchestratorAgent()
    try:
        await orchestrator.process_case(case, sse_callback)
    except Exception as e:
        logger.error(f"Error processing case {case.case_id}: {e}")
        case.status = CaseStatus.ERROR
        await save_case(case)
        await sse_callback(SSEEventType.ERROR.value, case.case_id, "orchestrator", {"error": str(e)})

# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.post("/api/cases", response_model=KYCCase)
async def create_case(submission: CustomerSubmission, background_tasks: BackgroundTasks):
    """Create a new KYC case from onboarding portal."""
    case = KYCCase(submission=submission)
    await save_case(case)
    
    # Send initial event
    # Note: No clients will be connected yet, but good for completeness if we had a global firehose
    
    # Start pipeline in background
    background_tasks.add_task(run_kyc_pipeline, case)
    
    return case

@app.get("/api/cases", response_model=List[dict])
async def get_all_cases():
    """Get all cases for the dashboard."""
    return await list_cases()

@app.get("/api/cases/{case_id}", response_model=KYCCase)
async def get_case_by_id(case_id: str):
    """Get full details of a specific case."""
    case = await get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    return case

@app.post("/api/cases/{case_id}/review", response_model=KYCCase)
async def review_case(case_id: str, review: ReviewDecisionRequest):
    """Submit human review decision."""
    case = await get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
        
    case.reviewer_id = review.reviewer_id
    case.reviewer_decision = review.decision
    case.reviewer_notes = review.notes
    case.reviewed_at = datetime.utcnow()
    
    # The human decision overrides the agent decision
    case.decision = review.decision
    case.status = CaseStatus.COMPLETED
    
    await save_case(case)
    return case

@app.get("/api/analytics", response_model=AnalyticsSummary)
async def get_analytics():
    """Get aggregate metrics."""
    cases = await list_cases()
    
    total = len(cases)
    if total == 0:
        return AnalyticsSummary(
            total_cases=0, approved=0, review=0, escalated=0, pending=0,
            avg_risk_score=0, avg_processing_time_ms=0, cases_today=0, approval_rate=0
        )
        
    approved = sum(1 for c in cases if c["decision"] == KYCDecision.APPROVE.value)
    review = sum(1 for c in cases if c["decision"] == KYCDecision.REVIEW.value)
    escalated = sum(1 for c in cases if c["decision"] == KYCDecision.ESCALATE.value)
    pending = sum(1 for c in cases if c["status"] in [CaseStatus.PENDING.value, CaseStatus.PROCESSING.value])
    
    scores = [c["risk_score"] for c in cases if c["risk_score"] is not None]
    avg_score = sum(scores) / len(scores) if scores else 0
    
    return AnalyticsSummary(
        total_cases=total,
        approved=approved,
        review=review,
        escalated=escalated,
        pending=pending,
        avg_risk_score=avg_score,
        avg_processing_time_ms=8500, # Simulated avg time
        cases_today=total,
        approval_rate=approved / total if total > 0 else 0
    )

# ---------------------------------------------------------------------------
# SSE Endpoint
# ---------------------------------------------------------------------------

@app.get("/api/cases/{case_id}/stream")
async def stream_case_events(request: Request, case_id: str):
    """Stream live agent events to the frontend."""
    queue = asyncio.Queue()
    
    if case_id not in active_connections:
        active_connections[case_id] = []
    active_connections[case_id].append(queue)
    
    async def event_generator():
        try:
            while True:
                # If client disconnects, stop
                if await request.is_disconnected():
                    break
                    
                # Wait for an event. SSE is a text protocol, so each message must
                # be encoded as fields followed by a blank line.
                try:
                    event: SSEEvent = await asyncio.wait_for(queue.get(), timeout=30.0)
                except asyncio.TimeoutError:
                    # Keep proxies and browsers from considering an idle stream dead.
                    yield "event: ping\ndata: {}\n\n"
                    continue

                yield f"event: message\ndata: {event.json()}\n\n"
                
                # Close connection if complete or error
                if event.event in [SSEEventType.CASE_COMPLETE, SSEEventType.ERROR]:
                    break
                    
        finally:
            if case_id in active_connections:
                active_connections[case_id].remove(queue)
                if not active_connections[case_id]:
                    del active_connections[case_id]
                    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )

# ---------------------------------------------------------------------------
# Static Files (Frontend)
# ---------------------------------------------------------------------------

# Mount frontend at the root. We do this last so API routes take precedence.
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
