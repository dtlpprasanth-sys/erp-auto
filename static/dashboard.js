document.addEventListener("DOMContentLoaded", function() {
    // --- 1. GATHER ALL ELEMENTS ---
    const dashboardView = document.getElementById('dashboard-view');
    const listView = document.getElementById('list-view');
    const listViewContainer = document.getElementById('list-view-container');
    const mainHeaderTitle = document.getElementById('main-header-title');
    const navButtons = document.querySelectorAll('.nav-view-btn');
    const detailsModalEl = document.getElementById('details-modal');
    const detailsModal = new bootstrap.Modal(detailsModalEl);
    let payablesChartInstance = null; // To hold the chart object

    // --- 2. HELPER FUNCTIONS ---
    const formatCurrency = (val) => val ? '₹' + val.toLocaleString('en-IN', {minimumFractionDigits:2, maximumFractionDigits:2}) : '₹0.00';
    const formatDate = (dateString) => dateString ? new Date(dateString).toLocaleDateString() : 'N/A';
    
    function showView(viewId) {
        dashboardView.style.display = 'none';
        listView.style.display = 'none';
        document.getElementById(viewId).style.display = 'block';
    }

    // --- 3. UI UPDATE FUNCTIONS ---

    // For the Dashboard View
    function updateKpiCards(data) {
        document.getElementById('kpi-total-invoices').innerText = data.total_invoices || 0;
        document.getElementById('kpi-total-amount').innerText = formatCurrency(data.total_amount);
        document.getElementById('kpi-pending-amount').innerText = formatCurrency(data.pending_amount);
        document.getElementById('kpi-overdue').innerText = data.overdue_invoices || 0;
    }

    function updateAgingReport(data, totalPending) {
        const container = document.getElementById('aging-report-container');
        container.innerHTML = '';
        const categories = {"Current": "success", "1-30 Days": "warning", "31-60 Days": "warning", "61-90 Days": "danger", "90+ Days": "danger"};
        
        for (const [cat, color] of Object.entries(categories)) {
            const item = (data.aging_report || []).find(d => d.category === cat) || { count: 0, total_balance: 0 };
            const percentage = totalPending > 0 ? (item.total_balance / totalPending) * 100 : 0;
            container.innerHTML += `
                <div class="aging-category">
                    <div class="aging-info">
                        <strong>${cat}</strong>
                        <div><span class="amount">${formatCurrency(item.total_balance)}</span><span class="count ms-2">(${item.count} invoices)</span></div>
                    </div>
                    <div class="progress mt-1"><div class="progress-bar bg-${color}" style="width: ${percentage}%"></div></div>
                </div>`;
        }
    }

    function drawCharts(chartData) {
        if (payablesChartInstance) payablesChartInstance.destroy();
        const payablesCtx = document.getElementById('payables-chart').getContext('2d');
        payablesChartInstance = new Chart(payablesCtx, {
            type: 'bar',
            data: { labels: chartData.payables.labels, datasets: [{ label: 'Monthly Payables', data: chartData.payables.data, backgroundColor: 'rgba(239, 68, 68, 0.5)' }] },
            options: { scales: { y: { beginAtZero: true } }, plugins: { legend: { display: false } } }
        });
        
        new Chart(document.getElementById('receivables-chart').getContext('2d'), { type: 'line', data: {labels: ['Jan','Feb','Mar'], datasets:[{label:'Receivables', data:[185,192,198],tension:0.3}]}, options:{plugins: { legend: { display: false }}}});
    }

    // For the List View
    async function loadListView(docType) {
        listViewContainer.innerHTML = '<p class="text-center p-5">Loading documents...</p>';
        try {
            const response = await fetch(`/api/documents/${docType}`);
            const documents = await response.json();
            if (documents.length === 0) {
                listViewContainer.innerHTML = `<p class="text-center p-5">No ${docType.replace('_', ' ')} found.</p>`;
                return;
            }
            const headers = ['Type', 'Number', 'From', 'Date', 'Total', 'Actions'];
            let tableHtml = `<table class="table table-hover"><thead><tr>${headers.map(h => `<th>${h}</th>`).join('')}</tr></thead><tbody>`;
            documents.forEach(doc => {
                tableHtml += `<tr>
                    <td><span class="badge bg-secondary">${doc.document_type || 'N/A'}</span></td>
                    <td>${doc.invoice_number || doc.po_number || doc.quotation_number || doc.rfq_number || 'N/A'}</td>
                    <td>${doc.source_metadata?.email_from || 'N/A'}</td>
                    <td>${formatDate(doc.source_metadata?.email_received_date)}</td>
                    <td>${formatCurrency(doc.financials?.total_amount)}</td>
                    <td><button class="btn btn-sm btn-outline-primary view-details-btn" data-details='${JSON.stringify(doc)}'><i class="bi bi-eye"></i> View</button></td>
                </tr>`;
            });
            listViewContainer.innerHTML = tableHtml + '</tbody></table>';
        } catch (error) { listViewContainer.innerHTML = `<p class="text-danger text-center p-5">Error: ${error.message}</p>`; }
    }
    
    function showDetailsModal(details) {
        const modalTitle = document.getElementById('details-modal-title');
        const modalBody = document.getElementById('details-modal-body');
        modalTitle.innerText = `${details.document_type} - ${details.invoice_number || details.po_number || 'Details'}`;
        const buildHtml = (obj) => {
            let html = '<div class="row">';
            for(const key in obj) {
                if (['_id', 'raw_text'].includes(key)) continue;
                const value = obj[key];
                const formattedKey = key.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
                html += `<div class="col-md-6 mb-3"><strong class="text-muted d-block">${formattedKey}</strong>`;
                if(Array.isArray(value)) {
                    html += '<table class="table table-sm table-bordered mt-2"><tbody>';
                    if (value.length > 0) value.forEach(item => { html += '<tr><td>' + Object.values(item).join('</td><td>') + '</td></tr>'; });
                    html += '</tbody></table>';
                } else if (typeof value === 'object' && value !== null) {
                    html += `<div class="card mt-1"><div class="card-body p-2">${buildHtml(value)}</div></div>`;
                } else {
                    html += `<span>₹{value || 'N/A'}</span>`;
                }
                html += '</div>';
            }
            return html + '</div>';
        };
        modalBody.innerHTML = buildHtml(details);
        detailsModal.show();
    }

    // --- 4. API CALLING FUNCTIONS ---
    async function loadDashboardData() {
        try {
            const [summaryRes, chartRes] = await Promise.all([ fetch('/api/invoices/summary'), fetch('/api/charts/monthly_summary') ]);
            if (!summaryRes.ok || !chartRes.ok) throw new Error('Failed to fetch all dashboard data');
            
            const summaryData = await summaryRes.json();
            const chartData = await chartRes.json();
            
            updateKpiCards(summaryData);
            updateAgingReport(summaryData, summaryData.pending_amount);
            drawCharts(chartData);
        } catch (error) { console.error("Error loading dashboard:", error); }
    }

    // --- 5. EVENT LISTENERS ---
    navButtons.forEach(button => {
        button.addEventListener('click', (e) => {
            e.preventDefault();
            navButtons.forEach(btn => btn.classList.remove('active'));
            button.classList.add('active');

            const viewId = button.dataset.view;
            mainHeaderTitle.innerText = button.innerText;
            showView(viewId);

            if (viewId === 'list-view') {
                loadListView(button.dataset.docType);
            } else {
                loadDashboardData();
            }
        });
    });

    document.body.addEventListener('click', (e) => {
        const viewButton = e.target.closest('.view-details-btn');
        if (viewButton) {
            const details = JSON.parse(viewButton.dataset.details);
            showDetailsModal(details);
        }
    });
    
    document.getElementById('fetch-emails-btn').addEventListener('click', () => {
        const btn = document.getElementById('fetch-emails-btn');
        btn.innerHTML = '<span class="spinner-border spinner-border-sm"></span> Fetching...';
        btn.disabled = true;
        fetch('/fetch-emails', { method: 'POST' })
            .then(res => res.json())
            .then(data => { alert(data.message); window.location.reload(); })
            .catch(err => alert('An error occurred.'))
            .finally(() => { btn.innerHTML = '<i class="bi bi-arrow-clockwise"></i> Fetch Emails'; btn.disabled = false; });
    });

    // --- 6. INITIAL LOAD ---
    loadDashboardData();
});