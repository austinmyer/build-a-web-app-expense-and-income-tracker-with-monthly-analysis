let barChart, doughnutIncome, doughnutExpense;

async function fetchSummary(year, month) {
  const res = await fetch(`/api/summary?year=${year}&month=${month}`);
  if (!res.ok) throw new Error('Failed to fetch summary');
  return res.json();
}

function ensureCharts(ctxBar, ctxIn, ctxEx) {
  if (!barChart) {
    barChart = new Chart(ctxBar, {
      type: 'bar',
      data: { labels: ['Income', 'Expense'], datasets: [{ label: 'Totals', data: [0,0], backgroundColor: ['#10b981','#ef4444'] }] },
      options: { responsive: true, plugins: { legend: { display: false } } }
    });
  }
  if (!doughnutIncome) {
    doughnutIncome = new Chart(ctxIn, {
      type: 'doughnut',
      data: { labels: [], datasets: [{ data: [], backgroundColor: [] }] },
      options: { responsive: true }
    });
  }
  if (!doughnutExpense) {
    doughnutExpense = new Chart(ctxEx, {
      type: 'doughnut',
      data: { labels: [], datasets: [{ data: [], backgroundColor: [] }] },
      options: { responsive: true }
    });
  }
}

function palette(n) {
  const base = ['#60a5fa','#34d399','#fbbf24','#f472b6','#a78bfa','#f87171','#22d3ee','#c084fc','#fb7185','#4ade80','#f59e0b'];
  const colors = [];
  for (let i=0;i<n;i++) colors.push(base[i % base.length]);
  return colors;
}

async function updateForMonth(ym) {
  const [y, m] = ym.split('-').map(v => parseInt(v, 10));
  try {
    const summary = await fetchSummary(y, m);
    const ctxBar = document.getElementById('barTotals').getContext('2d');
    const ctxIn = document.getElementById('doughnutIncome').getContext('2d');
    const ctxEx = document.getElementById('doughnutExpense').getContext('2d');
    ensureCharts(ctxBar, ctxIn, ctxEx);

    // Update bar totals
    barChart.data.datasets[0].data = [summary.total_income, summary.total_expense];
    barChart.update();

    // Update income doughnut
    const incLabels = summary.by_category_income.map(x => x.category);
    const incData = summary.by_category_income.map(x => x.amount);
    doughnutIncome.data.labels = incLabels;
    doughnutIncome.data.datasets[0].data = incData;
    doughnutIncome.data.datasets[0].backgroundColor = palette(incLabels.length);
    doughnutIncome.update();

    // Update expense doughnut
    const expLabels = summary.by_category_expense.map(x => x.category);
    const expData = summary.by_category_expense.map(x => x.amount);
    doughnutExpense.data.labels = expLabels;
    doughnutExpense.data.datasets[0].data = expData;
    doughnutExpense.data.datasets[0].backgroundColor = palette(expLabels.length);
    doughnutExpense.update();

    const st = document.getElementById('summaryText');
    st.textContent = `Income: ${summary.total_income.toFixed(2)} | Expense: ${summary.total_expense.toFixed(2)} | Net: ${(summary.net).toFixed(2)}`;
  } catch (e) {
    console.error(e);
    const st = document.getElementById('summaryText');
    st.textContent = 'Error loading summary.';
  }
}

window.addEventListener('DOMContentLoaded', () => {
  const monthPicker = document.getElementById('monthPicker');
  updateForMonth(monthPicker.value);
  monthPicker.addEventListener('change', () => updateForMonth(monthPicker.value));
});
