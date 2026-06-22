# AegisKYC — Agentic KYC Platform

A multi-agent AI platform that automates end-to-end **Know Your Customer (KYC)** due diligence. Built for the Hackathon.

## Features

- **Agentic Orchestration**: A central orchestrator dispatches 6 specialized AI agents (Doc Extraction, Data Enrichment, ID Verification, Compliance, Financial Profile, Escalation).
- **Explainable Risk Scoring**: A transparent, weighted scoring engine aggregates risk contributions from all agents with full evidence chains.
- **Human-in-the-Loop (HITL)**: A dedicated Compliance Officer Dashboard for reviewing flagged cases with full AI explainability.
- **Live Pipeline Streaming**: Server-Sent Events (SSE) stream agent progress and "thinking" traces live to the UI.
- **Hackathon Demo Scenarios**: Pre-canned scenarios (Clean, Review, Escalate) to reliably demonstrate edge cases without uploading real PII.

## Tech Stack

- **Backend**: Python, FastAPI, Pydantic, aiosqlite
- **Frontend**: Vanilla JS, HTML, CSS (Deep Dark Glassmorphism Theme), Chart.js
- **Simulated Agents**: Designed to be drop-in replacements for Gemini 2.0 Flash/Pro API calls.

## How to Run Locally

1. Create a virtual environment and install dependencies:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. Start the FastAPI server:
   ```bash
   uvicorn backend.main:app --reload
   ```

3. Open your browser:
   - Onboarding Portal: `http://localhost:8000/`
   - Compliance Dashboard: `http://localhost:8000/dashboard.html`
   - Admin Analytics: `http://localhost:8000/analytics.html`

## Demo Walkthrough

1. Go to `http://localhost:8000/` and select a demo scenario (Clean, Amber, or Red).
2. Click **Submit & Start Verification**.
3. Watch the live agent pipeline orchestrate the Due Diligence checks and assign a Risk Score.
4. If the case requires review (Amber/Red), navigate to the **Compliance Dashboard** to view the evidence, review the escalation summary, and make a manual decision.
