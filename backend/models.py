"""
Pydantic data models for the Agentic KYC Platform.
"""
from __future__ import annotations
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
import uuid


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class CaseStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    ERROR = "error"


class KYCDecision(str, Enum):
    APPROVE = "APPROVE"
    REVIEW = "REVIEW"
    ESCALATE = "ESCALATE"
    PENDING = "PENDING"


class AgentStatus(str, Enum):
    WAITING = "waiting"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


# ---------------------------------------------------------------------------
# Customer Submission
# ---------------------------------------------------------------------------

class CustomerSubmission(BaseModel):
    """Incoming onboarding request from the customer portal."""
    first_name: str
    last_name: str
    date_of_birth: str          # ISO date string YYYY-MM-DD
    nationality: str
    email: str
    phone: str
    address: str
    city: str
    country: str
    declared_income: float       # Annual income in USD
    employer: str
    document_type: str           # "passport" | "national_id" | "drivers_license"
    document_number: str
    # For hackathon demo: use a preset scenario instead of real file uploads
    demo_scenario: Optional[str] = None   # "clean" | "amber" | "red"


# ---------------------------------------------------------------------------
# Agent Result
# ---------------------------------------------------------------------------

class ToolCall(BaseModel):
    """A single tool invocation by an agent."""
    tool_name: str
    input: Dict[str, Any]
    output: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    duration_ms: int = 0


class AgentResult(BaseModel):
    """Output from a single specialized agent."""
    agent_id: str
    agent_name: str
    status: AgentStatus = AgentStatus.WAITING
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_ms: int = 0
    confidence: float = 0.0       # 0.0 – 1.0
    risk_contribution: float = 0.0  # Normalized risk score 0–100
    findings: Dict[str, Any] = Field(default_factory=dict)
    evidence: List[str] = Field(default_factory=list)  # Plaintext evidence statements
    flags: List[str] = Field(default_factory=list)     # Risk flags raised
    tool_calls: List[ToolCall] = Field(default_factory=list)
    reasoning: str = ""            # LLM reasoning narrative
    error: Optional[str] = None


# ---------------------------------------------------------------------------
# Risk Score
# ---------------------------------------------------------------------------

class RiskComponent(BaseModel):
    """Weighted score contribution from one agent."""
    agent_id: str
    agent_name: str
    raw_score: float        # 0–100
    weight: float           # 0.0–1.0
    weighted_score: float   # raw_score * weight
    key_factors: List[str]  # Human-readable reasons


class RiskScore(BaseModel):
    """Aggregated risk score from all agents."""
    total_score: float            # 0–100
    risk_level: RiskLevel
    decision: KYCDecision
    components: List[RiskComponent]
    score_breakdown: Dict[str, float]   # agent_id → weighted score
    explanation: str                     # Plain-English overall explanation
    computed_at: datetime = Field(default_factory=datetime.utcnow)


# ---------------------------------------------------------------------------
# KYC Case (central shared context)
# ---------------------------------------------------------------------------

class KYCCase(BaseModel):
    """The central shared context for a KYC investigation."""
    case_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Customer data
    submission: Optional[CustomerSubmission] = None

    # Case status
    status: CaseStatus = CaseStatus.PENDING
    decision: KYCDecision = KYCDecision.PENDING

    # Agent results keyed by agent_id
    agent_results: Dict[str, AgentResult] = Field(default_factory=dict)

    # Aggregated risk score
    risk_score: Optional[RiskScore] = None

    # Human review
    reviewer_id: Optional[str] = None
    reviewer_decision: Optional[KYCDecision] = None
    reviewer_notes: Optional[str] = None
    reviewed_at: Optional[datetime] = None

    # Final explanation for UI
    decision_explanation: str = ""
    escalation_summary: str = ""

    class Config:
        use_enum_values = False


# ---------------------------------------------------------------------------
# SSE Events
# ---------------------------------------------------------------------------

class SSEEventType(str, Enum):
    CASE_CREATED = "case_created"
    AGENT_START = "agent_start"
    AGENT_TOOL_CALL = "agent_tool_call"
    AGENT_THINKING = "agent_thinking"
    AGENT_COMPLETE = "agent_complete"
    AGENT_FAILED = "agent_failed"
    RISK_COMPUTED = "risk_computed"
    DECISION_MADE = "decision_made"
    CASE_COMPLETE = "case_complete"
    ERROR = "error"


class SSEEvent(BaseModel):
    """Server-Sent Event payload."""
    event: SSEEventType
    case_id: str
    agent_id: Optional[str] = None
    data: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# ---------------------------------------------------------------------------
# API Response models
# ---------------------------------------------------------------------------

class CaseListItem(BaseModel):
    case_id: str
    customer_name: str
    nationality: str
    status: CaseStatus
    decision: KYCDecision
    risk_score: Optional[float]
    risk_level: Optional[str]
    created_at: datetime
    reviewed_at: Optional[datetime]
    reviewer_decision: Optional[KYCDecision]


class ReviewDecisionRequest(BaseModel):
    reviewer_id: str
    decision: KYCDecision
    notes: str


class AnalyticsSummary(BaseModel):
    total_cases: int
    approved: int
    review: int
    escalated: int
    pending: int
    avg_risk_score: float
    avg_processing_time_ms: float
    cases_today: int
    approval_rate: float
