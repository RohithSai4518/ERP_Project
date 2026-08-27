/**
 * Nexus ERP Suite - Table Management & Search Utility
 */

const NexusTables = {
    initSearch() {
        const searchInputs = document.querySelectorAll('[data-table-search]');
        searchInputs.forEach(input => {
            const tableId = input.getAttribute('data-table-search');
            const table = document.getElementById(tableId);
            if (!table) return;

            input.addEventListener('input', function () {
                const term = this.value.toLowerCase().trim();
                const rows = table.querySelectorAll('tbody tr');
                rows.forEach(row => {
                    const text = row.textContent.toLowerCase();
                    row.style.display = text.includes(term) ? '' : 'none';
                });
            });
        });
    }
};

document.addEventListener('DOMContentLoaded', () => {
    NexusTables.initSearch();
});
