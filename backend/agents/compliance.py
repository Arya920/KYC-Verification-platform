import asyncio
from backend.models import KYCCase, AgentResult, ToolCall
from backend.agents.base import BaseAgent
from backend.mock_data import MOCK_SANCTIONS_LIST, MOCK_PEP_LIST

class ComplianceScreeningAgent(BaseAgent):
    def __init__(self):
        super().__init__("compliance", "Compliance Screening Agent")

    async def _execute_logic(self, case: KYCCase, result: AgentResult, sse_callback=None):
        name_to_check = case.submission.first_name + " " + case.submission.last_name if case.submission else "Unknown"

        await self._emit_thinking(f"Screening against global sanctions and watchlists for {name_to_check}...", case.case_id, sse_callback)
        await asyncio.sleep(1.8)

        # Basic fuzzy match simulation
        sanctions_hit = next((s for s in MOCK_SANCTIONS_LIST if s["name"].lower() == name_to_check.lower() or name_to_check.lower() in [a.lower() for a in s["aliases"]]), None)

        tool_s = ToolCall(
            tool_name="screen_sanctions",
            input={"name": name_to_check, "fuzzy_match": True},
            output={"hit": bool(sanctions_hit), "details": sanctions_hit},
            duration_ms=800
        )
        result.tool_calls.append(tool_s)
        await self._emit_tool_call(tool_s, case.case_id, sse_callback)

        await self._emit_thinking("Checking Politically Exposed Persons (PEP) lists...", case.case_id, sse_callback)
        await asyncio.sleep(1.0)

        pep_hit = next((p for p in MOCK_PEP_LIST if p["name"].lower() == name_to_check.lower()), None)
        
        tool_p = ToolCall(
            tool_name="check_pep_list",
            input={"name": name_to_check},
            output={"hit": bool(pep_hit), "details": pep_hit},
            duration_ms=450
        )
        result.tool_calls.append(tool_p)
        await self._emit_tool_call(tool_p, case.case_id, sse_callback)

        result.findings = {
            "sanctions_hit": bool(sanctions_hit),
            "sanctions_details": sanctions_hit,
            "pep_hit": bool(pep_hit),
            "pep_details": pep_hit
        }

        if sanctions_hit:
            result.flags.append(f"CRITICAL: Name match on Sanctions List ({sanctions_hit['list']}).")
            result.risk_contribution = 100
            result.confidence = 0.95
            result.evidence.append(f"Subject matches sanctioned entity '{sanctions_hit['name']}' designated for {sanctions_hit['reason']}.")
            result.reasoning = "A direct or high-confidence fuzzy match was found on a global sanctions list. Immediate rejection or escalation required."
        elif pep_hit:
            result.flags.append(f"PEP identified: {pep_hit['position']}.")
            result.risk_contribution = 65
            result.confidence = 0.90
            result.evidence.append(f"Subject identified as a Politically Exposed Person: {pep_hit['position']} in {pep_hit['country']}.")
            result.reasoning = "Subject is a PEP. Enhanced Due Diligence (EDD) is required, but it is not an automatic rejection."
        else:
            result.risk_contribution = 0
            result.confidence = 0.99
            result.evidence.append("No matches found on sanctions or PEP lists.")
            result.reasoning = "Screening cleared. No adverse compliance data found."
