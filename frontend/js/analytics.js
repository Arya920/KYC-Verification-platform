let decisionChartInstance = null;

document.addEventListener('DOMContentLoaded', () => {
    // Setup Chart default colors for our theme
    Chart.defaults.color = '#94a3b8';
    Chart.defaults.font.family = 'Inter';
    
    loadAnalytics();
});

async function loadAnalytics() {
    try {
        const res = await fetch('/api/analytics');
        const data = await res.json();
        
        // Update stats
        document.getElementById('stat-total').textContent = data.total_cases;
        document.getElementById('stat-approval-rate').textContent = Math.round(data.approval_rate * 100) + '%';
        document.getElementById('stat-time').textContent = (data.avg_processing_time_ms / 1000).toFixed(1) + 's';
        document.getElementById('stat-risk').textContent = data.avg_risk_score.toFixed(1);

        // Update Chart
        const ctx = document.getElementById('decisionChart').getContext('2d');
        
        const chartData = {
            labels: ['Auto-Approve', 'Human Review', 'Escalate'],
            datasets: [{
                data: [data.approved, data.review, data.escalated],
                backgroundColor: [
                    'rgba(16, 185, 129, 0.8)', // Success green
                    'rgba(245, 158, 11, 0.8)', // Warning orange
                    'rgba(239, 68, 68, 0.8)'   // Danger red
                ],
                borderColor: [
                    '#10b981',
                    '#f59e0b',
                    '#ef4444'
                ],
                borderWidth: 1,
                hoverOffset: 4
            }]
        };

        if (decisionChartInstance) {
            decisionChartInstance.data = chartData;
            decisionChartInstance.update();
        } else {
            decisionChartInstance = new Chart(ctx, {
                type: 'doughnut',
                data: chartData,
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            position: 'bottom',
                            labels: {
                                padding: 20,
                                font: {
                                    size: 12
                                }
                            }
                        }
                    },
                    cutout: '70%'
                }
            });
        }

    } catch (e) {
        console.error("Failed to load analytics", e);
    }
}
