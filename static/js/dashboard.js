let severityChart, timelineChart;
let currentFilter = 'all';

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    updateDashboard();
    
    // Refresh every 10 seconds
    setInterval(updateDashboard, 10000);
    
    // Update logs every 5 seconds
    setInterval(loadLogs, 5000);
});

async function updateDashboard() {
    try {
        // Update stats
        const stats = await fetch('/api/stats').then(r => r.json());
        document.getElementById('total-logs').textContent = stats.total_logs;
        document.getElementById('last-24h').textContent = stats.last_24h;
        document.getElementById('alert-count').textContent = stats.alert_count;
        document.getElementById('last-updated').textContent = new Date().toLocaleTimeString();
        
        // Update severity chart
        await updateSeverityChart();
        
        // Update timeline chart
        await updateTimelineChart();
        
        // Update recent alerts
        await loadAlerts();
        
        // Load logs
        await loadLogs();
        
    } catch (error) {
        console.error('Error updating dashboard:', error);
    }
}

async function updateSeverityChart() {
    try {
        const data = await fetch('/api/chart-data').then(r => r.json());
        
        const ctx = document.getElementById('severityChart').getContext('2d');
        
        if (severityChart) {
            severityChart.data.datasets[0].data = [data.normal, data.medium, data.alert];
            severityChart.update();
        } else {
            severityChart = new Chart(ctx, {
                type: 'doughnut',
                data: {
                    labels: ['Normal', 'Medium', 'Alert'],
                    datasets: [{
                        data: [data.normal, data.medium, data.alert],
                        backgroundColor: ['#28a745', '#ffc107', '#dc3545'],
                        borderColor: ['#fff', '#fff', '#fff'],
                        borderWidth: 2
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: true,
                    plugins: {
                        legend: {
                            position: 'bottom'
                        }
                    }
                }
            });
        }
    } catch (error) {
        console.error('Error updating severity chart:', error);
    }
}

async function updateTimelineChart() {
    try {
        const timelineData = await fetch('/api/timeline-data').then(r => r.json());
        
        const hours = Object.keys(timelineData).sort();
        const normalData = hours.map(h => timelineData[h]?.normal || 0);
        const mediumData = hours.map(h => timelineData[h]?.medium || 0);
        const alertData = hours.map(h => timelineData[h]?.alert || 0);
        
        const ctx = document.getElementById('timelineChart').getContext('2d');
        
        if (timelineChart) {
            timelineChart.data.labels = hours;
            timelineChart.data.datasets[0].data = normalData;
            timelineChart.data.datasets[1].data = mediumData;
            timelineChart.data.datasets[2].data = alertData;
            timelineChart.update();
        } else {
            timelineChart = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: hours,
                    datasets: [
                        {
                            label: 'Normal',
                            data: normalData,
                            borderColor: '#28a745',
                            backgroundColor: 'rgba(40, 167, 69, 0.1)',
                            tension: 0.1
                        },
                        {
                            label: 'Medium',
                            data: mediumData,
                            borderColor: '#ffc107',
                            backgroundColor: 'rgba(255, 193, 7, 0.1)',
                            tension: 0.1
                        },
                        {
                            label: 'Alert',
                            data: alertData,
                            borderColor: '#dc3545',
                            backgroundColor: 'rgba(220, 53, 69, 0.1)',
                            tension: 0.1
                        }
                    ]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: true,
                    plugins: {
                        legend: {
                            position: 'bottom'
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: true
                        }
                    }
                }
            });
        }
    } catch (error) {
        console.error('Error updating timeline chart:', error);
    }
}

async function loadAlerts() {
    try {
        const response = await fetch('/api/recent-alerts');
        const alerts = await response.json();
        
        const container = document.getElementById('alerts-container');
        
        if (alerts.length === 0) {
            container.innerHTML = '<p class="text-muted">No recent alerts</p>';
            return;
        }
        
        let html = '<div class="alert-list">';
        alerts.slice(0, 10).forEach(alert => {
            const time = new Date(alert.timestamp).toLocaleTimeString();
            html += `
                <div class="alert alert-danger mb-2">
                    <strong>${time}</strong> - ${alert.log_text.substring(0, 80)}...
                    <br><small>Classification: ${alert.classification} (${(alert.confidence * 100).toFixed(1)}%)</small>
                </div>
            `;
        });
        html += '</div>';
        container.innerHTML = html;
        
    } catch (error) {
        console.error('Error loading alerts:', error);
    }
}

async function loadLogs() {
    try {
        let url = '/api/logs';
        if (currentFilter !== 'all') {
            url += `?severity=${currentFilter}`;
        }
        
        const response = await fetch(url);
        const logs = await response.json();
        
        const tbody = document.getElementById('logs-body');
        
        if (logs.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted">No logs found</td></tr>';
            return;
        }
        
        let html = '';
        logs.forEach(log => {
            const time = new Date(log.timestamp).toLocaleTimeString();
            const severityColor = {
                'normal': 'success',
                'medium': 'warning',
                'alert': 'danger'
            }[log.severity] || 'secondary';
            
            const logText = log.log_text.length > 50 
                ? log.log_text.substring(0, 50) + '...' 
                : log.log_text;
            
            html += `
                <tr>
                    <td><small>${time}</small></td>
                    <td><span class="badge bg-${severityColor}">${log.severity.toUpperCase()}</span></td>
                    <td>${log.classification}</td>
                    <td><small>${logText}</small></td>
                    <td>${(log.confidence * 100).toFixed(1)}%</td>
                </tr>
            `;
        });
        
        tbody.innerHTML = html;
        
    } catch (error) {
        console.error('Error loading logs:', error);
    }
}

function filterLogs(severity) {
    currentFilter = severity;
    loadLogs();
}
