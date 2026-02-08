document.getElementById('analyze-btn').addEventListener('click', async () => {
    const question = document.getElementById('question').value;
    const scenario = document.getElementById('scenario').value;
    const resultsSection = document.getElementById('results-section');
    const loadingIndicator = document.getElementById('loading-indicator');
    const corepContainer = document.getElementById('corep-table-container');
    const auditLogPre = document.getElementById('audit-log');
    const warningsContainer = document.getElementById('warnings-container');

    // Reset UI
    resultsSection.classList.add('hidden');
    corepContainer.innerHTML = '';
    auditLogPre.textContent = '';
    warningsContainer.innerHTML = '';
    loadingIndicator.classList.remove('hidden');

    try {
        const response = await fetch('/api/analyze', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ question, scenario })
        });

        if (!response.ok) {
            throw new Error(`API Error: ${response.statusText}`);
        }

        const data = await response.json();

        lastAnalysisResults = data.corep_template;

        // Render COREP Table
        renderCorepTable(data.corep_template, corepContainer);

        // Render Audit Log (Pretty JSON)
        auditLogPre.textContent = JSON.stringify(data.audit_log, null, 2);

        // Render Warnings
        if (data.warnings && data.warnings.length > 0) {
            const warningDiv = document.createElement('div');
            warningDiv.className = 'warning-box';
            warningDiv.innerHTML = '<strong>Warnings:</strong><br>' + data.warnings.join('<br>');
            warningsContainer.appendChild(warningDiv);
        }

        resultsSection.classList.remove('hidden');

    } catch (error) {
        alert('An error occurred: ' + error.message);
    } finally {
        loadingIndicator.classList.add('hidden');
    }
});

let lastAnalysisResults = [];

document.getElementById('download-btn').addEventListener('click', async () => {
    if (!lastAnalysisResults || lastAnalysisResults.length === 0) {
        alert('No data to download.');
        return;
    }

    try {
        const response = await fetch('/api/export-excel', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(lastAnalysisResults)
        });

        if (!response.ok) {
            throw new Error('Download failed');
        }

        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'corep_report.xlsx';
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        a.remove();

    } catch (error) {
        alert('Error downloading Excel: ' + error.message);
    }
});

function renderCorepTable(rows, container) {
    if (!rows || rows.length === 0) {
        container.innerHTML = '<p>No reporting rows generated.</p>';
        return;
    }

    const table = document.createElement('table');

    // Header
    const thead = document.createElement('thead');
    thead.innerHTML = `
        <tr>
            <th>Row</th>
            <th>Description</th>
            <th>Value</th>
            <th>Justification (Rule IDs)</th>
        </tr>
    `;
    table.appendChild(thead);

    // Body
    const tbody = document.createElement('tbody');
    rows.forEach(row => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td>${escapeHtml(row.corep_row)}</td>
            <td>${escapeHtml(row.description)}</td>
            <td>${escapeHtml(row.value)}</td>
            <td>${row.justification_rules.join(', ')}</td>
        `;
        tbody.appendChild(tr);
    });
    table.appendChild(tbody);

    container.appendChild(table);
}

function escapeHtml(text) {
    if (!text) return '';
    return text
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}
