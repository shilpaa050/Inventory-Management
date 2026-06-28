/**
 * Inventory Management System - Charts Configuration
 */

// Global chart instances
let stockDistributionChart = null;
let categoryChart = null;

/**
 * Initialize Dashboard Charts
 */
function initDashboardCharts(stockData, categoryData) {
    initStockDistributionChart(stockData);
    initCategoryChart(categoryData);
}

/**
 * Stock Distribution Chart (Bar Chart)
 */
function initStockDistributionChart(data) {
    const ctx = document.getElementById('stockDistributionChart');
    if (!ctx) return;
    
    // Destroy existing chart if it exists
    if (stockDistributionChart) {
        stockDistributionChart.destroy();
    }
    
    stockDistributionChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: ['In Stock', 'Low Stock', 'Out of Stock'],
            datasets: [{
                label: 'Products',
                data: [data.in_stock, data.low_stock, data.out_stock],
                backgroundColor: [
                    'rgba(34, 197, 94, 0.8)',
                    'rgba(245, 158, 11, 0.8)',
                    'rgba(239, 68, 68, 0.8)'
                ],
                borderColor: [
                    'rgb(34, 197, 94)',
                    'rgb(245, 158, 11)',
                    'rgb(239, 68, 68)'
                ],
                borderWidth: 1,
                borderRadius: 6
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    backgroundColor: 'rgba(30, 41, 59, 0.95)',
                    titleFont: {
                        family: "'Inter', sans-serif",
                        size: 13
                    },
                    bodyFont: {
                        family: "'Inter', sans-serif",
                        size: 12
                    },
                    padding: 12,
                    cornerRadius: 8
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        stepSize: 1,
                        font: {
                            family: "'Inter', sans-serif",
                            size: 11
                        }
                    },
                    grid: {
                        color: 'rgba(0, 0, 0, 0.05)'
                    }
                },
                x: {
                    ticks: {
                        font: {
                            family: "'Inter', sans-serif",
                            size: 11
                        }
                    },
                    grid: {
                        display: false
                    }
                }
            }
        }
    });
}

/**
 * Category Distribution Chart (Doughnut Chart)
 */
function initCategoryChart(data) {
    const ctx = document.getElementById('categoryChart');
    if (!ctx) return;
    
    // Destroy existing chart if it exists
    if (categoryChart) {
        categoryChart.destroy();
    }
    
    // Generate colors based on number of categories
    const colors = generateChartColors(data.labels.length);
    
    categoryChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: data.labels,
            datasets: [{
                data: data.data,
                backgroundColor: colors.background,
                borderColor: colors.border,
                borderWidth: 2,
                hoverOffset: 10
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: '65%',
            plugins: {
                legend: {
                    position: 'right',
                    labels: {
                        font: {
                            family: "'Inter', sans-serif",
                            size: 11
                        },
                        padding: 15,
                        usePointStyle: true,
                        pointStyle: 'circle'
                    }
                },
                tooltip: {
                    backgroundColor: 'rgba(30, 41, 59, 0.95)',
                    titleFont: {
                        family: "'Inter', sans-serif",
                        size: 13
                    },
                    bodyFont: {
                        family: "'Inter', sans-serif",
                        size: 12
                    },
                    padding: 12,
                    cornerRadius: 8
                }
            }
        }
    });
}

/**
 * Generate Chart Colors
 */
function generateChartColors(count) {
    const baseColors = [
        { bg: 'rgba(79, 70, 229, 0.8)', border: 'rgb(79, 70, 229)' },
        { bg: 'rgba(14, 165, 233, 0.8)', border: 'rgb(14, 165, 233)' },
        { bg: 'rgba(34, 197, 94, 0.8)', border: 'rgb(34, 197, 94)' },
        { bg: 'rgba(245, 158, 11, 0.8)', border: 'rgb(245, 158, 11)' },
        { bg: 'rgba(239, 68, 68, 0.8)', border: 'rgb(239, 68, 68)' },
        { bg: 'rgba(168, 85, 247, 0.8)', border: 'rgb(168, 85, 247)' },
        { bg: 'rgba(236, 72, 153, 0.8)', border: 'rgb(236, 72, 153)' },
        { bg: 'rgba(20, 184, 166, 0.8)', border: 'rgb(20, 184, 166)' },
        { bg: 'rgba(249, 115, 22, 0.8)', border: 'rgb(249, 115, 22)' },
        { bg: 'rgba(132, 204, 22, 0.8)', border: 'rgb(132, 204, 22)' }
    ];
    
    const background = [];
    const border = [];
    
    for (let i = 0; i < count; i++) {
        const color = baseColors[i % baseColors.length];
        background.push(color.bg);
        border.push(color.border);
    }
    
    return { background, border };
}

/**
 * Update Charts with new data (for AJAX updates)
 */
function updateCharts(newStockData, newCategoryData) {
    if (stockDistributionChart) {
        stockDistributionChart.data.datasets[0].data = [
            newStockData.in_stock,
            newStockData.low_stock,
            newStockData.out_stock
        ];
        stockDistributionChart.update();
    }
    
    if (categoryChart) {
        categoryChart.data.labels = newCategoryData.labels;
        categoryChart.data.datasets[0].data = newCategoryData.data;
        categoryChart.update();
    }
}

/**
 * Destroy all charts
 */
function destroyAllCharts() {
    if (stockDistributionChart) {
        stockDistributionChart.destroy();
        stockDistributionChart = null;
    }
    if (categoryChart) {
        categoryChart.destroy();
        categoryChart = null;
    }
}

// Export functions
window.ChartUtils = {
    initDashboardCharts,
    updateCharts,
    destroyAllCharts
};
