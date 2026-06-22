import asyncio
import time
from backend.models import KYCCase, AgentResult, ToolCall
from backend.agents.base import BaseAgent, get_scenario_data

class DocExtractionAgent(BaseAgent):
    def __init__(self):
        super().__init__("doc_extraction", "Document Extraction Agent")

    async def _execute_logic(self, case: KYCCase, result: AgentResult, sse_callback=None):
        await self._emit_thinking("Analyzing uploaded documents...", case.case_id, sse_callback)
        await asyncio.sleep(1.5)
        
        scenario_data = get_scenario_data(case)["doc_extraction"]
        
        tool = ToolCall(
            tool_name="gemini_vision_ocr",
            input={"document_type": case.submission.document_type if case.submission else "passport"},
            output=scenario_data,
            duration_ms=850
        )
        result.tool_calls.append(tool)
        await self._emit_tool_call(tool, case.case_id, sse_callback)
        
        await self._emit_thinking("Extracting key fields...", case.case_id, sse_callback)
        await asyncio.sleep(1.0)
        
        result.findings = scenario_data
        result.confidence = 0.96
        
        # Risk logic
        if case.submission:
            if case.submission.first_name.lower() not in scenario_data["name"].lower():
                result.flags.append("Name mismatch between form and document.")
                result.risk_contribution = 60
                result.evidence.append(f"Form name '{case.submission.first_name}' does not match document name '{scenario_data['name']}'.")
            else:
                result.risk_contribution = 10
                result.evidence.append("Document fields match submitted form data.")
        
        result.reasoning = "Successfully extracted text from document. All required fields are present and legible."
