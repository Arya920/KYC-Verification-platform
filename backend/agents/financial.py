import asyncio
from backend.models import KYCCase, AgentResult, ToolCall
from backend.agents.base import BaseAgent, get_scenario_data

class FinancialProfileAgent(BaseAgent):
    def __init__(self):
        super().__init__("financial", "Financial Profile Agent")

    async def _execute_logic(self, case: KYCCase, result: AgentResult, sse_callback=None):
        await self._emit_thinking("Analyzing transaction history from bank statements...", case.case_id, sse_callback)
        await asyncio.sleep(2.5)

        scenario_data = get_scenario_data(case)["financial"]

        tool = ToolCall(
            tool_name="analyze_transactions",
            input={"declared_income": case.submission.declared_income if case.submission else 0},
            output={"income_consistency": scenario_data["income_consistency"], "unusual_patterns": scenario_data["unusual_patterns"]},
            duration_ms=1800
        )
        result.tool_calls.append(tool)
        await self._emit_tool_call(tool, case.case_id, sse_callback)

        await self._emit_thinking("Running AML pattern detection algorithms...", case.case_id, sse_callback)
        await asyncio.sleep(1.5)

        result.findings = scenario_data
        result.reasoning = scenario_data["summary"]

        if scenario_data["unusual_patterns"]:
            result.flags.append("Unusual transaction patterns detected.")
            result.risk_contribution = 75
            result.confidence = 0.88
            result.evidence.append(scenario_data["summary"])
        elif not scenario_data["income_consistency"]:
            result.flags.append("Declared income does not match transaction volume.")
            result.risk_contribution = 45
            result.confidence = 0.85
            result.evidence.append("Incoming funds significantly diverge from declared annual income.")
        else:
            result.risk_contribution = 5
            result.confidence = 0.92
            result.evidence.append("Financial profile is consistent with declared occupation and income.")
