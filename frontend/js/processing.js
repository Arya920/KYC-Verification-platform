document.addEventListener('DOMContentLoaded', () => {
    const urlParams = new URLSearchParams(window.location.search);
    const caseId = urlParams.get('case_id');
    
    if (!caseId) {
        alert("No Case ID provided!");
        window.location.href = '/';
        return;
    }

    document.getElementById('case-id-display').textContent = caseId.split('-')[0];

    // Helper to write to agent terminal
    function logToTerminal(agentId, html) {
        const term = document.getElementById(`term-${agentId}`);
        if (!term) return;
        term.innerHTML += `<p>${html}</p>`;
        term.scrollTop = term.scrollHeight;
    }

    // Connect to SSE
    const eventSource = new EventSource(`/api/cases/${caseId}/stream`);

    // We fake the orchestrator starting immediately
    document.getElementById('node-orchestrator').classList.add('running');
    document.querySelector('#node-orchestrator .node-status-text').textContent = 'Orchestrating...';
    logToTerminal('orchestrator', '<span class="system">[SYSTEM]</span> Received Case. Dispatching agents...');

    eventSource.onmessage = (event) => {
        const data = JSON.parse(event.data);
        const type = data.event;
        const agent = data.agent_id;
        const payload = data.data;

        // Skip orchestrator completion for node visual state, we keep it pulsing until case end
        const node = document.getElementById(`node-${agent}`);
        const statusText = node ? node.querySelector('.node-status-text') : null;

        switch (type) {
            case 'agent_start':
                if (node) {
                    node.classList.remove('completed');
                    node.classList.add('running');
                    if (statusText) statusText.textContent = 'Running';
                }
                logToTerminal('orchestrator', `> Dispatched agent: <strong>${agent}</strong>`);
                logToTerminal(agent, '<span class="system">[INIT]</span> Booting agent context...');
                
                // Show escalation node if it starts
                if (agent === 'escalation') {
                    document.getElementById('node-escalation').style.display = 'flex';
                }
                break;

            case 'agent_thinking':
                logToTerminal(agent, `<span class="system">[THINK]</span> ${payload.message}`);
                break;

            case 'agent_tool_call':
                logToTerminal(agent, `<span class="tool">[TOOL] ${payload.tool_name}</span>(${JSON.stringify(payload.input)})`);
                setTimeout(() => {
                    logToTerminal(agent, `<span class="result">↳ ${JSON.stringify(payload.output).substring(0, 50)}... [${payload.duration_ms}ms]</span>`);
                }, payload.duration_ms); // Fake delay for output
                break;

            case 'agent_complete':
                if (node && agent !== 'orchestrator') {
                    node.classList.remove('running');
                    node.classList.add('completed');
                    if (statusText) statusText.textContent = 'Completed';
                }
                logToTerminal(agent, `<span class="system">[DONE]</span> Risk contribution: ${payload.risk_contribution}`);
                logToTerminal('orchestrator', `<span class="system">[OK]</span> ${agent} completed successfully.`);
                break;

            case 'risk_computed':
                // Update Risk Engine UI
                const score = payload.total_score;
                const circle = document.getElementById('score-circle');
                document.getElementById('score-val').textContent = score;
                
                if (score <= 40) {
                    circle.style.borderColor = 'var(--success)';
                    circle.style.boxShadow = '0 0 30px var(--success-glow)';
                } else if (score <= 70) {
                    circle.style.borderColor = 'var(--warning)';
                    circle.style.boxShadow = '0 0 30px var(--warning-glow)';
                } else {
                    circle.style.borderColor = 'var(--danger)';
                    circle.style.boxShadow = '0 0 30px var(--danger-glow)';
                }
                break;

            case 'decision_made':
                const box = document.getElementById('decision-box');
                const title = document.getElementById('final-decision');
                const exp = document.getElementById('decision-explanation');
                
                box.style.display = 'block';
                exp.textContent = payload.explanation;
                
                if (payload.decision === 'APPROVE') {
                    box.className = 'decision-box approve';
                    title.innerHTML = '<i class="fa-solid fa-check-circle"></i> AUTO-APPROVED';
                } else if (payload.decision === 'REVIEW') {
                    box.className = 'decision-box review';
                    title.innerHTML = '<i class="fa-solid fa-triangle-exclamation"></i> REVIEW REQUIRED';
                } else {
                    box.className = 'decision-box escalate';
                    title.innerHTML = '<i class="fa-solid fa-ban"></i> ESCALATED';
                }
                break;

            case 'case_complete':
                document.getElementById('node-orchestrator').classList.remove('running');
                document.getElementById('node-orchestrator').classList.add('completed');
                document.querySelector('#node-orchestrator .node-status-text').textContent = 'Completed';
                logToTerminal('orchestrator', '<span class="system">[FINISH]</span> All workflows complete. Connection closed.');
                document.getElementById('dashboard-btn').style.display = 'inline-flex';
                eventSource.close();
                break;
                
            case 'error':
                logToTerminal(agent || 'orchestrator', `<span class="system" style="color:red">[ERROR] ${payload.error}</span>`);
                break;
        }
    };

    eventSource.onerror = (err) => {
        console.error("SSE Error:", err);
        // Only log if we haven't finished naturally
        if (document.getElementById('dashboard-btn').style.display !== 'inline-flex') {
            logToTerminal('orchestrator', '<span class="system" style="color:red">[NET] Connection lost.</span>');
            eventSource.close();
        }
    };
});
