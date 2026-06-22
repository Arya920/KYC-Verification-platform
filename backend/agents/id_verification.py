import asyncio
from backend.models import KYCCase, AgentResult, ToolCall
from backend.agents.base import BaseAgent, get_scenario_data

class IDVerificationAgent(BaseAgent):
    def __init__(self):
        super().__init__("id_verification", "Identity Verification Agent")

    async def _execute_logic(self, case: KYCCase, result: AgentResult, sse_callback=None):
        await self._emit_thinking("Performing biometric face match...", case.case_id, sse_callback)
        await asyncio.sleep(2.0)
        
        scenario_data = get_scenario_data(case)["id_verification"]
        
        tool = ToolCall(
            tool_name="compare_face_biometric",
            input={"selfie_image": "blob:...", "doc_image": "blob:..."},
            output={"match_score": scenario_data["face_match_score"]},
            duration_ms=1200
        )
        result.tool_calls.append(tool)
        await self._emit_tool_call(tool, case.case_id, sse_callback)

        await self._emit_thinking("Checking document holograms and MRZ integrity...", case.case_id, sse_callback)
        await asyncio.sleep(1.5)

        result.findings = scenario_data
        
        score = scenario_data["face_match_score"]
        if score < 0.85:
            result.flags.append("Low biometric match score.")
            result.risk_contribution = 85
            result.confidence = 0.9
            result.evidence.append(f"Face match score is {score}, which is below the safe threshold.")
            result.reasoning = "The selfie does not strongly match the photo on the provided ID."
        else:
            result.risk_contribution = 5
            result.confidence = 0.95
            result.evidence.append(f"Strong biometric match (score: {score}).")
            result.reasoning = "Biometric verification passed. Document appears authentic."
