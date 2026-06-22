import asyncio
from backend.models import KYCCase, AgentResult, ToolCall
from backend.agents.base import BaseAgent

class EscalationAgent(BaseAgent):
    def __init__(self):
        super().__init__("escalation", "Escalation Agent")

    async def _execute_logic(self, case: KYCCase, result: AgentResult, sse_callback=None):
        await self._emit_thinking("Reviewing findings from all previous agents...", case.case_id, sse_callback)
        await asyncio.sleep(1.5)

        # Collect flags from all agents
        all_flags = []
        for agent_id, a_result in case.agent_results.items():
            if agent_id != self.agent_id and a_result.flags:
                all_flags.extend(a_result.flags)

        tool = ToolCall(
            tool_name="compile_review_package",
            input={"risk_score": case.risk_score.total_score if case.risk_score else 0, "flags_count": len(all_flags)},
            output={"status": "compiled"},
            duration_ms=500
        )
        result.tool_calls.append(tool)
        await self._emit_tool_call(tool, case.case_id, sse_callback)

        await self._emit_thinking("Generating plain-English escalation summary...", case.case_id, sse_callback)
        await asyncio.sleep(2.0)

        if not all_flags:
            summary = "Case was auto-approved. No significant risk flags were raised during the automated due diligence process."
        else:
            summary = f"Case requires human review. The automated system detected {len(all_flags)} risk flags across the investigation. "
            if case.risk_score and case.risk_score.total_score >= 70:
                summary += "Critical risk factors present. Please review the specific compliance and financial alerts immediately."
            else:
                summary += "Please review the flagged items to determine if they can be cleared."

        result.findings = {"summary": summary, "total_flags": len(all_flags)}
        result.reasoning = "Successfully compiled the review package for the compliance officer."
        result.confidence = 1.0
        result.risk_contribution = 0  # Doesn't add risk itself

        case.escalation_summary = summary
