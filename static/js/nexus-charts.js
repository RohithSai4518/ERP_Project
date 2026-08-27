/**
 * Nexus ERP Suite - Pure SVG Charting Engine
 * Zero external dependencies. High-performance, responsive line charts, bar charts, and donut charts.
 */

const NexusCharts = {
    colors: ['#2563eb', '#16a34a', '#d97706', '#dc2626', '#9333ea', '#0284c7', '#ea580c', '#059669'],

    renderLineChart(container, labels, values, title = '') {
        if (!container || !values || values.length === 0) return;
        const width = container.clientWidth || 500;
        const height = container.clientHeight || 260;
        const padding = 40;

        const maxVal = Math.max(...values, 100);
        const minVal = Math.min(...values, 0);
        const range = maxVal - minVal || 1;

        const points = values.map((val, idx) => {
            const x = padding + (idx * (width - 2 * padding)) / (values.length - 1 || 1);
            const y = height - padding - ((val - minVal) / range) * (height - 2 * padding);
            return { x, y, val, label: labels[idx] || '' };
        });

        const pathD = points.reduce((acc, pt, i) => i === 0 ? `M ${pt.x},${pt.y}` : `${acc} L ${pt.x},${pt.y}`, '');
        const areaD = `${pathD} L ${points[points.length - 1].x},${height - padding} L ${points[0].x},${height - padding} Z`;

        let svg = `<svg viewBox="0 0 ${width} ${height}" width="100%" height="100%" xmlns="http://www.w3.org/2000/svg">
            <defs>
                <linearGradient id="lineGrad" x1="0%" y1="0%" x2="0%" y2="100%">
                    <stop offset="0%" stop-color="#2563eb" stop-opacity="0.3"/>
                    <stop offset="100%" stop-color="#2563eb" stop-opacity="0.0"/>
                </linearGradient>
            </defs>
            <!-- Grid Lines -->
            <line x1="${padding}" y1="${padding}" x2="${width - padding}" y2="${padding}" stroke="#e2e8f0" stroke-dasharray="4"/>
            <line x1="${padding}" y1="${height / 2}" x2="${width - padding}" y2="${height / 2}" stroke="#e2e8f0" stroke-dasharray="4"/>
            <line x1="${padding}" y1="${height - padding}" x2="${width - padding}" y2="${height - padding}" stroke="#cbd5e1" stroke-width="1.5"/>

            <!-- Gradient Area -->
            <path d="${areaD}" fill="url(#lineGrad)"/>

            <!-- Line Path -->
            <path d="${pathD}" fill="none" stroke="#2563eb" stroke-width="3" stroke-linecap="round"/>
        `;

        // Points & Labels
        points.forEach((pt) => {
            svg += `
                <circle cx="${pt.x}" cy="${pt.y}" r="5" fill="#ffffff" stroke="#2563eb" stroke-width="2.5">
                    <title>${pt.label}: $${pt.val.toLocaleString()}</title>
                </circle>
                <text x="${pt.x}" y="${height - padding + 20}" font-size="11" fill="#64748b" text-anchor="middle">${pt.label}</text>
            `;
        });

        svg += `</svg>`;
        container.innerHTML = svg;
    },

    renderDonutChart(container, labels, values) {
        if (!container || !values || values.length === 0) return;
        const width = container.clientWidth || 320;
        const height = container.clientHeight || 260;
        const cx = width / 2;
        const cy = height / 2 - 20;
        const radius = Math.min(cx, cy) - 20;
        const innerRadius = radius * 0.55;

        const total = values.reduce((a, b) => a + b, 0);
        if (total === 0) {
            container.innerHTML = `<div style="text-align:center;color:#64748b;padding:2rem;">No data available</div>`;
            return;
        }

        let startAngle = 0;
        let slices = '';
        let legend = '<div style="display:flex;flex-wrap:wrap;gap:8px;justify-content:center;margin-top:10px;">';

        values.forEach((val, i) => {
            const sliceAngle = (val / total) * 2 * Math.PI;
            const endAngle = startAngle + sliceAngle;
            const color = this.colors[i % this.colors.length];

            const x1 = cx + radius * Math.cos(startAngle);
            const y1 = cy + radius * Math.sin(startAngle);
            const x2 = cx + radius * Math.cos(endAngle);
            const y2 = cy + radius * Math.sin(endAngle);

            const ix1 = cx + innerRadius * Math.cos(endAngle);
            const iy1 = cy + innerRadius * Math.sin(endAngle);
            const ix2 = cx + innerRadius * Math.cos(startAngle);
            const iy2 = cy + innerRadius * Math.sin(startAngle);

            const largeArc = sliceAngle > Math.PI ? 1 : 0;
            const d = `M ${x1} ${y1} A ${radius} ${radius} 0 ${largeArc} 1 ${x2} ${y2} L ${ix1} ${iy1} A ${innerRadius} ${innerRadius} 0 ${largeArc} 0 ${ix2} ${iy2} Z`;

            slices += `<path d="${d}" fill="${color}"><title>${labels[i]}: $${val.toLocaleString()} (${Math.round((val / total) * 100)}%)</title></path>`;
            legend += `<span style="font-size:11px;display:inline-flex;align-items:center;gap:4px;"><span style="width:10px;height:10px;background:${color};border-radius:2px;display:inline-block;"></span>${labels[i]}</span>`;

            startAngle = endAngle;
        });

        legend += '</div>';

        const svg = `<svg viewBox="0 0 ${width} ${height - 40}" width="100%" height="${height - 40}">
            ${slices}
            <text x="${cx}" y="${cy}" font-size="14" font-weight="bold" fill="#0f172a" text-anchor="middle" dominant-baseline="middle">$${Math.round(total).toLocaleString()}</text>
        </svg>${legend}`;

        container.innerHTML = svg;
    },

    autoInit() {
        const lineContainers = document.querySelectorAll('[data-chart-type="line"]');
        lineContainers.forEach(container => {
            try {
                const labels = JSON.parse(container.getAttribute('data-labels') || '[]');
                const values = JSON.parse(container.getAttribute('data-values') || '[]');
                this.renderLineChart(container, labels, values);
            } catch (e) {
                console.error("Error initializing line chart", e);
            }
        });

        const donutContainers = document.querySelectorAll('[data-chart-type="donut"]');
        donutContainers.forEach(container => {
            try {
                const labels = JSON.parse(container.getAttribute('data-labels') || '[]');
                const values = JSON.parse(container.getAttribute('data-values') || '[]');
                this.renderDonutChart(container, labels, values);
            } catch (e) {
                console.error("Error initializing donut chart", e);
            }
        });
    }
};

document.addEventListener('DOMContentLoaded', () => {
    NexusCharts.autoInit();
});
