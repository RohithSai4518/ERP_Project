/**
 * Nexus ERP Suite - Dynamic Formsets & Line Item Manager
 */

const NexusForms = {
    initLineItemCalculators() {
        const itemTables = document.querySelectorAll('.dynamic-items-table');
        itemTables.forEach(table => {
            table.addEventListener('input', function (e) {
                if (e.target.matches('.item-qty, .item-price, .item-tax, .item-discount')) {
                    const row = e.target.closest('tr');
                    NexusForms.calculateRowTotal(row);
                    NexusForms.calculateGrandTotal(table);
                }
            });
        });
    },

    calculateRowTotal(row) {
        if (!row) return;
        const qtyEl = row.querySelector('.item-qty');
        const priceEl = row.querySelector('.item-price');
        const taxEl = row.querySelector('.item-tax');
        const discountEl = row.querySelector('.item-discount');
        const totalEl = row.querySelector('.item-total');

        const qty = parseFloat(qtyEl ? qtyEl.value : 0) || 0;
        const price = parseFloat(priceEl ? priceEl.value : 0) || 0;
        const tax = parseFloat(taxEl ? taxEl.value : 0) || 0;
        const discount = parseFloat(discountEl ? discountEl.value : 0) || 0;

        const subtotal = qty * price;
        const discountAmount = subtotal * (discount / 100);
        const taxableAmount = subtotal - discountAmount;
        const taxAmount = taxableAmount * (tax / 100);
        const rowTotal = taxableAmount + taxAmount;

        if (totalEl) {
            totalEl.textContent = '$' + rowTotal.toFixed(2);
            if (totalEl.tagName === 'INPUT') totalEl.value = rowTotal.toFixed(2);
        }
    },

    calculateGrandTotal(table) {
        if (!table) return;
        let grandTotal = 0;
        const totals = table.querySelectorAll('.item-total');
        totals.forEach(el => {
            const val = parseFloat(el.textContent.replace('$', '') || el.value || 0) || 0;
            grandTotal += val;
        });

        const grandTotalEl = document.getElementById('grandTotalDisplay');
        if (grandTotalEl) {
            grandTotalEl.textContent = '$' + grandTotal.toFixed(2);
        }
    }
};

document.addEventListener('DOMContentLoaded', () => {
    NexusForms.initLineItemCalculators();
});
