let decisionChartInstance = null;

document.addEventListener('DOMContentLoaded', () => {
    // Setup Chart default colors for our theme
    Chart.defaults.color = '#757575';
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
                    'rgba(46, 125, 50, 0.85)',  // Corporate green
                    'rgba(230, 81, 0, 0.85)',   // Corporate orange
                    'rgba(198, 40, 40, 0.85)'   // Corporate red
                ],
                borderColor: [
                    '#2e7d32',
                    '#e65100',
                    '#c62828'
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
