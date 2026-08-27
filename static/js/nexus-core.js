/**
 * Nexus ERP Suite - Core Framework Utilities
 * Theme switching, responsive drawer toggling, user dropdown, flash alerts, and live notifications.
 */

document.addEventListener('DOMContentLoaded', function () {
    // 1. Theme Management (Light / Dark)
    const themeToggleBtn = document.getElementById('themeToggleBtn');
    const htmlEl = document.documentElement;
    const currentTheme = localStorage.getItem('nexus_theme') || 'light';
    
    htmlEl.setAttribute('data-theme', currentTheme);
    if (themeToggleBtn) {
        themeToggleBtn.textContent = currentTheme === 'dark' ? '☀️' : '🌙';
        themeToggleBtn.addEventListener('click', function () {
            const isDark = htmlEl.getAttribute('data-theme') === 'dark';
            const newTheme = isDark ? 'light' : 'dark';
            htmlEl.setAttribute('data-theme', newTheme);
            localStorage.setItem('nexus_theme', newTheme);
            themeToggleBtn.textContent = newTheme === 'dark' ? '☀️' : '🌙';
        });
    }

    // 2. Responsive Sidebar Toggle
    const sidebarToggle = document.getElementById('sidebarToggle');
    const sidebar = document.getElementById('sidebar');
    if (sidebarToggle && sidebar) {
        sidebarToggle.addEventListener('click', function (e) {
            e.stopPropagation();
            sidebar.classList.toggle('open');
        });

        document.addEventListener('click', function (e) {
            if (!sidebar.contains(e.target) && !sidebarToggle.contains(e.target)) {
                sidebar.classList.remove('open');
            }
        });
    }

    // 3. User Menu Dropdown
    const userMenuBtn = document.getElementById('userMenuBtn');
    const userDropdownPane = document.getElementById('userDropdownPane');
    if (userMenuBtn && userDropdownPane) {
        userMenuBtn.addEventListener('click', function (e) {
            e.stopPropagation();
            userDropdownPane.classList.toggle('show');
        });

        document.addEventListener('click', function (e) {
            if (!userDropdownPane.contains(e.target) && !userMenuBtn.contains(e.target)) {
                userDropdownPane.classList.remove('show');
            }
        });
    }

    // 4. Auto-dismiss Flash Alerts
    const alerts = document.querySelectorAll('.nexus-alert');
    alerts.forEach(function (alert) {
        setTimeout(function () {
            alert.style.opacity = '0';
            alert.style.transition = 'opacity 0.5s ease';
            setTimeout(function () {
                alert.remove();
            }, 500);
        }, 5000);
    });
});
