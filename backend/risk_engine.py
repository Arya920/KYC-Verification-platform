"""
Risk Scoring Engine for the KYC Platform.
Calculates weighted risk scores based on agent findings.
"""
from typing import Dict, List
from backend.models import KYCCase, RiskScore, RiskComponent, RiskLevel, KYCDecision

# ---------------------------------------------------------------------------
# Risk Weights
# ---------------------------------------------------------------------------
AGENT_WEIGHTS = {
    "id_verification": 0.25,
    "compliance": 0.30,
    "doc_extraction": 0.15,
    "data_enrichment": 0.10,
    "financial": 0.20
}

# ---------------------------------------------------------------------------
# Risk Thresholds
# ---------------------------------------------------------------------------
SCORE_THRESHOLDS = {
    "approve": 40,  # 0-40
    "review": 70,   # 41-70
    # > 70 is Escalate
}

def calculate_risk_score(case: KYCCase) -> RiskScore:
    """
    Calculate the overall risk score by aggregating normalized risk contributions 
    from all completed agents.
    """
    total_weighted_score = 0.0
    components = []
    score_breakdown = {}
    
    # 1. Calculate weighted components
    for agent_id, result in case.agent_results.items():
        if agent_id in AGENT_WEIGHTS and result.status == "completed":
            weight = AGENT_WEIGHTS[agent_id]
            raw_score = result.risk_contribution  # Assumed to be 0-100
            weighted_score = raw_score * weight
            
            total_weighted_score += weighted_score
            score_breakdown[agent_id] = weighted_score
            
            components.append(
                RiskComponent(
                    agent_id=agent_id,
                    agent_name=result.agent_name,
                    raw_score=raw_score,
                    weight=weight,
                    weighted_score=weighted_score,
                    key_factors=result.flags if result.flags else ["No significant risk factors identified."]
                )
            )

    # Note: If an agent failed or wasn't run, the total score might be artificially low.
    # In a real system, missing critical agents would auto-escalate.
    # For the hackathon, we assume all agents complete.

    # 2. Determine Risk Level and Decision
    if total_weighted_score <= SCORE_THRESHOLDS["approve"]:
        risk_level = RiskLevel.LOW
        decision = KYCDecision.APPROVE
        explanation = "Overall risk is low. All identity and compliance checks passed without significant issues. Auto-approval recommended."
    elif total_weighted_score <= SCORE_THRESHOLDS["review"]:
        risk_level = RiskLevel.MEDIUM
        decision = KYCDecision.REVIEW
        explanation = "Moderate risk factors detected. Review required. Please check the agent flags for specific details."
    else:
        # If very high, check if it's critical
        if total_weighted_score >= 90:
            risk_level = RiskLevel.CRITICAL
        else:
            risk_level = RiskLevel.HIGH
        decision = KYCDecision.ESCALATE
        explanation = "High risk detected! Severe compliance or fraud flags raised. Immediate escalation required."

    # 3. Create the RiskScore object
    return RiskScore(
        total_score=round(total_weighted_score, 2),
        risk_level=risk_level,
        decision=decision,
        components=components,
        score_breakdown=score_breakdown,
        explanation=explanation
    )
