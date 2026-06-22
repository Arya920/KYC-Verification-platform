import asyncio
from backend.models import KYCCase, AgentResult, ToolCall
from backend.agents.base import BaseAgent, get_scenario_data
from backend.mock_data import MOCK_PUBLIC_RECORDS

class DataEnrichmentAgent(BaseAgent):
    def __init__(self):
        super().__init__("data_enrichment", "Data Enrichment Agent")

    async def _execute_logic(self, case: KYCCase, result: AgentResult, sse_callback=None):
        # Wait for doc extraction to finish in a real system. Here we assume it's done or we use form data.
        name_to_lookup = case.submission.first_name + " " + case.submission.last_name if case.submission else "Unknown"
        
        doc_result = case.agent_results.get("doc_extraction")
        if doc_result and "name" in doc_result.findings:
             name_to_lookup = doc_result.findings["name"]

        await self._emit_thinking(f"Looking up public records for {name_to_lookup}...", case.case_id, sse_callback)
        await asyncio.sleep(1.2)

        record = MOCK_PUBLIC_RECORDS.get(name_to_lookup, {})
        
        tool = ToolCall(
            tool_name="search_public_records",
            input={"entity_name": name_to_lookup},
            output=record if record else {"status": "not_found"},
            duration_ms=600
        )
        result.tool_calls.append(tool)
        await self._emit_tool_call(tool, case.case_id, sse_callback)

        await self._emit_thinking("Cross-referencing address and employment history...", case.case_id, sse_callback)
        await asyncio.sleep(1.0)

        result.findings = record
        
        if record:
             result.confidence = 0.85
             result.reasoning = f"Found matching public records for {name_to_lookup}."
             
             if case.submission and case.submission.employer not in record.get("employers", []):
                  result.flags.append("Declared employer not found in public records.")
                  result.risk_contribution = 30
                  result.evidence.append(f"Public records show employers: {', '.join(record.get('employers', []))} but form says {case.submission.employer}.")
             else:
                  result.risk_contribution = 5
                  result.evidence.append("Employment history consistent with public records.")
        else:
             result.confidence = 0.4
             result.risk_contribution = 40
             result.flags.append("Thin file / No public records found.")
             result.evidence.append("Entity resolution failed to find public footprint.")
             result.reasoning = "Could not locate the individual in standard public databases."
