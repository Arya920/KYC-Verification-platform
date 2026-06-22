import asyncio
import time
from typing import Dict, Any, List
from datetime import datetime
from backend.models import AgentResult, AgentStatus, ToolCall, KYCCase
from backend.mock_data import DEMO_SCENARIOS

class BaseAgent:
    def __init__(self, agent_id: str, agent_name: str):
        self.agent_id = agent_id
        self.agent_name = agent_name

    async def run(self, case: KYCCase, sse_callback=None) -> AgentResult:
        """
        Main entry point for the agent.
        Simulates work, updates status, and returns the result.
        """
        start_time = datetime.utcnow()
        start_ms = time.time()
        
        # Initialize result
        result = AgentResult(
            agent_id=self.agent_id,
            agent_name=self.agent_name,
            status=AgentStatus.RUNNING,
            started_at=start_time
        )
        
        if sse_callback:
            await sse_callback("AGENT_START", case.case_id, self.agent_id, {"status": "running"})

        try:
            # Simulate thinking and tool execution
            await self._execute_logic(case, result, sse_callback)
            result.status = AgentStatus.COMPLETED
            
        except Exception as e:
            result.status = AgentStatus.FAILED
            result.error = str(e)
            if sse_callback:
                await sse_callback("AGENT_FAILED", case.case_id, self.agent_id, {"error": str(e)})

        result.completed_at = datetime.utcnow()
        result.duration_ms = int((time.time() - start_ms) * 1000)

        if result.status == AgentStatus.COMPLETED and sse_callback:
            await sse_callback("AGENT_COMPLETE", case.case_id, self.agent_id, result.dict())

        return result

    async def _execute_logic(self, case: KYCCase, result: AgentResult, sse_callback=None):
        """Override this in subclasses to provide specific agent logic."""
        pass

    async def _emit_thinking(self, msg: str, case_id: str, sse_callback=None):
        if sse_callback:
            await sse_callback("AGENT_THINKING", case_id, self.agent_id, {"message": msg})
            
    async def _emit_tool_call(self, tool: ToolCall, case_id: str, sse_callback=None):
        if sse_callback:
            await sse_callback("AGENT_TOOL_CALL", case_id, self.agent_id, tool.dict())

def get_scenario_data(case: KYCCase) -> Dict[str, Any]:
    scenario_key = case.submission.demo_scenario if case.submission and case.submission.demo_scenario else "clean"
    return DEMO_SCENARIOS.get(scenario_key, DEMO_SCENARIOS["clean"])
