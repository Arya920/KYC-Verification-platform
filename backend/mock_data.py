"""
Mock data for the Agentic KYC Platform demo.
Contains mock sanctions lists, PEP lists, and demo scenario data.
"""

from typing import Dict, List, Any

# ---------------------------------------------------------------------------
# Mock Sanctions List (OFAC style)
# ---------------------------------------------------------------------------
MOCK_SANCTIONS_LIST = [
    {
        "name": "Alexey Volkov",
        "aliases": ["Alexei Volcov", "Aleksandr Volkov"],
        "dob": "1975-04-12",
        "nationality": "Russia",
        "reason": "Specially Designated National - Cybercrime",
        "list": "OFAC SDN"
    },
    {
        "name": "Maria Garcia",
        "aliases": ["Maria G. Lopez"],
        "dob": "1982-11-05",
        "nationality": "Colombia",
        "reason": "Narcotics Trafficking",
        "list": "OFAC SDN"
    },
    {
        "name": "John Smith", # Common name for false positive demo
        "aliases": ["Johnny Smith", "J. Smith"],
        "dob": "1960-01-01",
        "nationality": "United Kingdom",
        "reason": "Financial Fraud",
        "list": "UK Consolidated List"
    }
]

# ---------------------------------------------------------------------------
# Mock Politically Exposed Persons (PEP) List
# ---------------------------------------------------------------------------
MOCK_PEP_LIST = [
    {
        "name": "Elena Rostova",
        "dob": "1968-08-22",
        "country": "Bulgaria",
        "position": "Minister of Finance",
        "risk_level": "High"
    },
    {
        "name": "David Chen",
        "dob": "1972-03-15",
        "country": "Singapore",
        "position": "Head of Sovereign Wealth Fund",
        "risk_level": "Medium"
    }
]

# ---------------------------------------------------------------------------
# Mock External Data (Public Records / Business Registries)
# ---------------------------------------------------------------------------
MOCK_PUBLIC_RECORDS = {
    "Sarah Jenkins": {
        "verified_address": "123 Tech Lane, San Francisco, CA",
        "employers": ["TechCorp Inc.", "Startup LLC"],
        "business_interests": [],
        "adverse_media": []
    },
    "Alexey Volkov": {
        "verified_address": "Unknown",
        "employers": ["Shell Company A"],
        "business_interests": ["Crypto Exchange Ltd"],
        "adverse_media": ["Article 1: Suspected ties to ransomware group", "Article 2: Money laundering investigation"]
    },
    "Elena Rostova": {
        "verified_address": "Sofia, Bulgaria",
        "employers": ["Government of Bulgaria"],
        "business_interests": ["State Gas Company (Board Member)"],
        "adverse_media": ["Article: Allegations of nepotism in recent contract awards"]
    }
}

# ---------------------------------------------------------------------------
# Demo Scenarios (Pre-canned responses for hackathon reliability)
# ---------------------------------------------------------------------------

DEMO_SCENARIOS = {
    "clean": {
        "description": "A completely clean customer. Should auto-approve.",
        "doc_extraction": {
            "name": "Sarah Jenkins",
            "dob": "1990-05-15",
            "document_number": "P12345678",
            "expiry": "2030-01-01",
            "address": "123 Tech Lane, San Francisco, CA"
        },
        "id_verification": {
            "face_match_score": 0.98,
            "liveness_passed": True,
            "document_authentic": True
        },
        "financial": {
            "income_consistency": True,
            "unusual_patterns": False,
            "summary": "Regular salary deposits matching declared income. No unusual outflows."
        }
    },
    "amber": {
        "description": "A PEP with some complex financials. Needs human review.",
        "doc_extraction": {
            "name": "Elena Rostova",
            "dob": "1968-08-22",
            "document_number": "B98765432",
            "expiry": "2028-10-10",
            "address": "Sofia, Bulgaria"
        },
        "id_verification": {
            "face_match_score": 0.95,
            "liveness_passed": True,
            "document_authentic": True
        },
        "financial": {
            "income_consistency": False,
            "unusual_patterns": True,
            "summary": "Large incoming wire transfers from offshore entities not fully explained by declared government salary."
        }
    },
    "red": {
        "description": "A known sanctioned individual trying to open an account. Must escalate/reject.",
        "doc_extraction": {
            "name": "Alexey Volkov",
            "dob": "1975-04-12",
            "document_number": "R11223344",
            "expiry": "2025-12-31",
            "address": "Moscow, Russia"
        },
        "id_verification": {
            "face_match_score": 0.82,
            "liveness_passed": True,
            "document_authentic": True # Real document, bad guy
        },
        "financial": {
            "income_consistency": False,
            "unusual_patterns": True,
            "summary": "Multiple small structured deposits followed by immediate transfers to crypto exchanges."
        }
    }
}
