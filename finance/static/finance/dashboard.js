function parseChartData(elementId) {
    const element = document.getElementById(elementId);
    if (!element) {
        return null;
    }

    try {
        return JSON.parse(element.textContent);
    } catch (error) {
        return null;
    }
}

function buildChart(canvasId, config) {
    const canvas = document.getElementById(canvasId);
    if (!canvas || !window.Chart) {
        return;
    }

    new Chart(canvas, config);
}

function hasMeaningfulValues(items, key) {
    return Array.isArray(items) && items.some((item) => Number(item[key]) > 0);
}

function setEmptyState(canvasId, isEmpty) {
    const emptyState = document.getElementById(`${canvasId}-empty`);
    if (!emptyState) {
        return;
    }
    emptyState.style.display = isEmpty ? "flex" : "none";
}

const trendData = parseChartData("trend-data");
if (trendData) {
    buildChart("trendChart", {
        type: "line",
        data: {
            labels: trendData.map((item) => item.month),
            datasets: [
                {
                    label: "Income",
                    data: trendData.map((item) => item.income),
                    borderColor: "#297a52",
                    backgroundColor: "rgba(41, 122, 82, 0.15)",
                    tension: 0.3,
                    fill: true,
                },
                {
                    label: "Expenses",
                    data: trendData.map((item) => item.expense),
                    borderColor: "#a84632",
                    backgroundColor: "rgba(168, 70, 50, 0.12)",
                    tension: 0.3,
                    fill: true,
                },
            ],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
        },
    });
}

const pieData = parseChartData("pie-data");
if (pieData) {
    const isEmpty = !hasMeaningfulValues(pieData, "total");
    setEmptyState("pieChart", isEmpty);

    buildChart("pieChart", {
        type: "pie",
        data: {
            labels: isEmpty ? ["Income", "Expenses"] : pieData.map((item) => item.label),
            datasets: [
                {
                    data: isEmpty ? [1, 1] : pieData.map((item) => item.total),
                    backgroundColor: isEmpty
                        ? ["rgba(41, 122, 82, 0.32)", "rgba(168, 70, 50, 0.24)"]
                        : ["#297a52", "#a84632", "#004643", "#f4b942"],
                    borderColor: isEmpty ? ["#297a52", "#a84632"] : "#ffffff",
                    borderWidth: isEmpty ? 1 : 2,
                },
            ],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: "bottom",
                    labels: {
                        color: "#172121",
                    },
                },
                tooltip: {
                    enabled: !isEmpty,
                },
            },
        },
    });
}

const barData = parseChartData("bar-data");
if (barData) {
    const isEmpty = !hasMeaningfulValues(barData, "total");
    setEmptyState("barChart", isEmpty);

    buildChart("barChart", {
        type: "bar",
        data: {
            labels: isEmpty ? ["Income", "Expense", "Savings"] : barData.map((item) => item.category),
            datasets: [
                {
                    label: "Amount",
                    data: isEmpty ? [0, 0, 0] : barData.map((item) => item.total),
                    backgroundColor: isEmpty
                        ? ["rgba(0, 70, 67, 0.35)", "rgba(41, 122, 82, 0.3)", "rgba(244, 185, 66, 0.28)"]
                        : ["#004643", "#297a52", "#f4b942", "#a84632", "#6e7f80", "#c97c5d"],
                    borderRadius: 12,
                    borderSkipped: false,
                },
            ],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        display: !isEmpty,
                    },
                    grid: {
                        color: "rgba(23, 33, 33, 0.08)",
                    },
                },
                x: {
                    grid: {
                        display: false,
                    },
                },
            },
            plugins: {
                legend: {
                    display: false,
                },
                tooltip: {
                    enabled: !isEmpty,
                },
            },
        },
    });
}
