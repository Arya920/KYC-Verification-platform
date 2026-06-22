import asyncio
import logging
from typing import Callable, Any
from backend.models import KYCCase, CaseStatus, KYCDecision
from backend.agents.doc_extraction import DocExtractionAgent
from backend.agents.data_enrichment import DataEnrichmentAgent
from backend.agents.id_verification import IDVerificationAgent
from backend.agents.compliance import ComplianceScreeningAgent
from backend.agents.financial import FinancialProfileAgent
from backend.agents.escalation import EscalationAgent
from backend.risk_engine import calculate_risk_score
from backend.database import save_case

logger = logging.getLogger(__name__)

class OrchestratorAgent:
    """
    Central coordinator that manages the execution flow of all KYC agents.
    """
    def __init__(self):
        # Instantiate the agents
        self.doc_agent = DocExtractionAgent()
        self.enrichment_agent = DataEnrichmentAgent()
        self.id_agent = IDVerificationAgent()
        self.compliance_agent = ComplianceScreeningAgent()
        self.financial_agent = FinancialProfileAgent()
        self.escalation_agent = EscalationAgent()

    async def process_case(self, case: KYCCase, sse_callback: Callable[[str, str, str, Any], None] = None):
        """
        Execute the agent pipeline for a given case.
        """
        case.status = CaseStatus.PROCESSING
        await save_case(case)

        # 1. Document Extraction (Foundational)
        doc_result = await self.doc_agent.run(case, sse_callback)
        case.agent_results[self.doc_agent.agent_id] = doc_result
        await save_case(case)

        # 2. Parallel Agents: Enrichment, ID Verify, Compliance, Financial
        # In a real async system, we could run these concurrently with asyncio.gather
        # For the demo SSE stream to look good, we run them sequentially but fast
        agents_to_run = [
            self.enrichment_agent,
            self.id_agent,
            self.compliance_agent,
            self.financial_agent
        ]

        for agent in agents_to_run:
            result = await agent.run(case, sse_callback)
            case.agent_results[agent.agent_id] = result
            await save_case(case)

        # 3. Calculate Risk Score
        case.risk_score = calculate_risk_score(case)
        case.decision = case.risk_score.decision
        case.decision_explanation = case.risk_score.explanation
        
        if sse_callback:
            await sse_callback("RISK_COMPUTED", case.case_id, "orchestrator", case.risk_score.dict())

        # 4. Escalation (if needed)
        if case.decision in [KYCDecision.REVIEW, KYCDecision.ESCALATE]:
            esc_result = await self.escalation_agent.run(case, sse_callback)
            case.agent_results[self.escalation_agent.agent_id] = esc_result
        else:
            case.escalation_summary = "Auto-approved. No escalation required."
            
        case.status = CaseStatus.COMPLETED
        await save_case(case)

        if sse_callback:
            await sse_callback("DECISION_MADE", case.case_id, "orchestrator", {"decision": case.decision.value, "explanation": case.decision_explanation})
            await sse_callback("CASE_COMPLETE", case.case_id, "orchestrator", {})

        return case
