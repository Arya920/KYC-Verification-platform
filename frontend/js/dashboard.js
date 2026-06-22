let activeCaseId = null;

document.addEventListener('DOMContentLoaded', () => {
    loadQueue();
    // Poll queue every 10 seconds
    setInterval(loadQueue, 10000);
});

async function loadQueue() {
    try {
        const res = await fetch('/api/cases');
        const cases = await res.json();
        
        const list = document.getElementById('queue-list');
        document.getElementById('queue-count').textContent = cases.length;
        
        if (cases.length === 0) {
            list.innerHTML = '<div style="text-align: center; padding: 2rem; color: var(--text-muted);">Queue is empty.</div>';
            return;
        }

        list.innerHTML = '';
        
        cases.forEach(c => {
            const item = document.createElement('div');
            item.className = `queue-item ${c.case_id === activeCaseId ? 'active' : ''}`;
            item.onclick = () => loadCaseDetails(c.case_id, item);
            
            let badgeClass = 'pending';
            if (c.decision === 'APPROVE') badgeClass = 'low';
            if (c.decision === 'REVIEW') badgeClass = 'medium';
            if (c.decision === 'ESCALATE') badgeClass = 'high';
            
            item.innerHTML = `
                <div class="queue-item-header">
                    <div class="queue-item-name">${c.customer_name || 'Processing...'}</div>
                    <span class="badge ${badgeClass}">${c.decision}</span>
                </div>
                <div class="queue-item-meta">
                    <span>${new Date(c.created_at).toLocaleTimeString()}</span>
                    <span>Score: ${c.risk_score || '--'}</span>
                </div>
            `;
            list.appendChild(item);
        });
    } catch (e) {
        console.error("Failed to load queue", e);
    }
}

async function loadCaseDetails(caseId, itemElement) {
    activeCaseId = caseId;
    
    // Update active state in queue
    document.querySelectorAll('.queue-item').forEach(el => el.classList.remove('active'));
    if (itemElement) itemElement.classList.add('active');
    
    document.getElementById('empty-detail').style.display = 'none';
    document.getElementById('case-detail').style.display = 'flex';
    const content = document.getElementById('detail-content');
    content.innerHTML = '<div style="text-align: center; padding: 2rem;"><i class="fa-solid fa-spinner fa-spin"></i> Loading...</div>';

    try {
        const res = await fetch(`/api/cases/${caseId}`);
        const caseData = await res.json();
        
        document.getElementById('detail-name').textContent = 
            caseData.submission ? `${caseData.submission.first_name} ${caseData.submission.last_name}` : 'Unknown';
        document.getElementById('detail-id').textContent = caseId;
        document.getElementById('detail-status').textContent = `Status: ${caseData.status}`;
        
        const score = caseData.risk_score ? caseData.risk_score.total_score : 0;
        document.getElementById('detail-score').textContent = score;
        
        const circle = document.getElementById('detail-score-circle');
        if (score <= 40) circle.style.borderColor = 'var(--success)';
        else if (score <= 70) circle.style.borderColor = 'var(--warning)';
        else circle.style.borderColor = 'var(--danger)';

        // Build Content
        let html = '';

        // Escalation Summary if exists
        if (caseData.escalation_summary) {
            html += `
                <div class="summary-box">
                    <h4><i class="fa-solid fa-robot"></i> AI Orchestrator Summary</h4>
                    <p>${caseData.escalation_summary}</p>
                </div>
            `;
        }

        // Render agent findings
        if (caseData.agent_results) {
            const agentNames = {
                'doc_extraction': 'Document Extraction',
                'data_enrichment': 'Data Enrichment',
                'id_verification': 'ID Verification',
                'compliance': 'Compliance Screening',
                'financial': 'Financial Profile'
            };

            for (const [id, name] of Object.entries(agentNames)) {
                const result = caseData.agent_results[id];
                if (!result) continue;

                let cardClass = 'success';
                if (result.risk_contribution > 60) cardClass = 'danger';
                else if (result.risk_contribution > 30) cardClass = 'warning';

                let evidenceHtml = result.evidence.map(e => `<li>${e}</li>`).join('');
                if (!evidenceHtml) evidenceHtml = '<li>No specific evidence provided.</li>';

                html += `
                    <div class="evidence-card ${cardClass}">
                        <div class="evidence-header">
                            <div class="evidence-title">
                                <span>${name}</span>
                            </div>
                            <span class="badge ${cardClass === 'danger' ? 'high' : cardClass === 'warning' ? 'medium' : 'low'}">
                                Risk: ${result.risk_contribution}
                            </span>
                        </div>
                        <div style="font-size: 0.85rem; color: var(--text-muted); margin-bottom: 0.5rem; font-style: italic;">
                            "${result.reasoning}"
                        </div>
                        <ul class="evidence-list">
                            ${evidenceHtml}
                        </ul>
                    </div>
                `;
            }
        }

        content.innerHTML = html;

        // Action bar visibility
        const actionBar = document.getElementById('action-bar');
        if (caseData.reviewer_decision) {
            actionBar.innerHTML = `
                <div style="text-align: center; width: 100%; color: var(--text-muted);">
                    <i class="fa-solid fa-check-double"></i> Case closed. Decision: <strong>${caseData.reviewer_decision}</strong>
                </div>
            `;
        } else {
            // Restore action bar
            actionBar.innerHTML = `
                <div class="reviewer-notes">
                    <input type="text" id="reviewer-notes" placeholder="Add reviewer notes..." style="width: 100%; background: var(--bg-dark);">
                </div>
                <button class="btn btn-success" onclick="submitDecision('APPROVE')"><i class="fa-solid fa-check"></i> Approve</button>
                <button class="btn btn-danger" onclick="submitDecision('ESCALATE')"><i class="fa-solid fa-ban"></i> Reject</button>
            `;
        }

    } catch (e) {
        content.innerHTML = `<div style="color: var(--danger);">Failed to load case details.</div>`;
        console.error(e);
    }
}

async function submitDecision(decision) {
    if (!activeCaseId) return;
    
    const notes = document.getElementById('reviewer-notes').value;
    
    try {
        const res = await fetch(`/api/cases/${activeCaseId}/review`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                reviewer_id: 'officer_01',
                decision: decision,
                notes: notes
            })
        });
        
        if (res.ok) {
            // Reload
            loadQueue();
            loadCaseDetails(activeCaseId);
        } else {
            alert("Failed to submit decision");
        }
    } catch (e) {
        console.error(e);
        alert("Error submitting decision");
    }
}
