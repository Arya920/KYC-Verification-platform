import json
import logging
from typing import List, Optional
import aiosqlite
from backend.models import KYCCase, CaseStatus, KYCDecision

logger = logging.getLogger(__name__)

DB_PATH = "kyc_platform.db"

async def init_db():
    """Initialize the SQLite database with the required tables."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS cases (
                case_id TEXT PRIMARY KEY,
                customer_name TEXT,
                nationality TEXT,
                status TEXT,
                decision TEXT,
                risk_score REAL,
                risk_level TEXT,
                created_at TIMESTAMP,
                updated_at TIMESTAMP,
                reviewed_at TIMESTAMP,
                reviewer_decision TEXT,
                data JSON
            )
            """
        )
        await db.commit()
        logger.info("Database initialized successfully.")

async def save_case(case: KYCCase):
    """Save or update a KYC Case in the database."""
    async with aiosqlite.connect(DB_PATH) as db:
        customer_name = ""
        nationality = ""
        if case.submission:
            customer_name = f"{case.submission.first_name} {case.submission.last_name}"
            nationality = case.submission.nationality
            
        risk_score_val = None
        risk_level = None
        if case.risk_score:
            risk_score_val = case.risk_score.total_score
            risk_level = case.risk_score.risk_level.value

        case_json = case.json()

        await db.execute(
            """
            INSERT INTO cases (
                case_id, customer_name, nationality, status, decision,
                risk_score, risk_level, created_at, updated_at, reviewed_at,
                reviewer_decision, data
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(case_id) DO UPDATE SET
                status=excluded.status,
                decision=excluded.decision,
                risk_score=excluded.risk_score,
                risk_level=excluded.risk_level,
                updated_at=excluded.updated_at,
                reviewed_at=excluded.reviewed_at,
                reviewer_decision=excluded.reviewer_decision,
                data=excluded.data
            """,
            (
                case.case_id,
                customer_name,
                nationality,
                case.status.value,
                case.decision.value,
                risk_score_val,
                risk_level,
                case.created_at,
                case.updated_at,
                case.reviewed_at,
                case.reviewer_decision.value if case.reviewer_decision else None,
                case_json
            )
        )
        await db.commit()

async def get_case(case_id: str) -> Optional[KYCCase]:
    """Retrieve a KYC Case by its ID."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT data FROM cases WHERE case_id = ?", (case_id,)) as cursor:
            row = await cursor.fetchone()
            if row:
                return KYCCase.parse_raw(row["data"])
            return None

async def list_cases() -> List[dict]:
    """List all cases for the dashboard queue."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            """
            SELECT case_id, customer_name, nationality, status, decision, 
                   risk_score, risk_level, created_at, reviewed_at, reviewer_decision
            FROM cases 
            ORDER BY created_at DESC
            """
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
