/**
 * TRIAGEIQ Dashboard Controller
 * Handles dashboard statistics animations, real-time clock updates,
 * scroll-to-top widgets, sorting tables, and dark mode triggers.
 */
document.addEventListener('DOMContentLoaded', () => {
    // ==========================================================================
    // 1. DYNAMIC SYSTEM DATE-TIME CLOCK
    // ==========================================================================
    const initClock = () => {
        const topNav = document.querySelector('.navbar-custom .ms-auto');
        if (topNav) {
            const clockSpan = document.createElement('span');
            clockSpan.className = 'navbar-text text-muted me-3 d-none d-lg-inline-block small';
            clockSpan.id = 'systemClock';
            topNav.insertBefore(clockSpan, topNav.firstChild);

            const tick = () => {
                const now = new Date();
                clockSpan.innerHTML = `<i class="fa-regular fa-clock me-1 text-primary"></i> ${now.toLocaleString()}`;
            };
            tick();
            setInterval(tick, 1000);
        }
    };
    initClock();

    // ==========================================================================
    // 2. STATISTICS NUMERIC COUNTERS ANIMATION
    // ==========================================================================
    const animateCounters = () => {
        const counters = document.querySelectorAll('.dashboard-card h3');
        counters.forEach(counter => {
            const targetVal = parseInt(counter.innerText.trim(), 10);
            if (!isNaN(targetVal) && targetVal > 0) {
                let current = 0;
                const increment = Math.ceil(targetVal / 30);
                const step = 20;

                const timer = setInterval(() => {
                    current += increment;
                    if (current >= targetVal) {
                        counter.innerText = targetVal;
                        clearInterval(timer);
                    } else {
                        counter.innerText = current;
                    }
                }, step);
            }
        });
    };
    animateCounters();

    // ==========================================================================
    // 3. TABLE COLUMN SORTING
    // ==========================================================================
    const initTableSort = () => {
        const table = document.querySelector('table');
        if (!table) return;

        const headers = table.querySelectorAll('thead th');
        const tbody = table.querySelector('tbody');
        const rows = Array.from(tbody.querySelectorAll('tr'));

        headers.forEach((header, index) => {
            if (header.innerText.trim().toLowerCase() !== 'action') {
                header.style.cursor = 'pointer';
                // Hover highlight indicators
                header.title = "Click to sort column";
                
                header.addEventListener('click', () => {
                    const sortDirection = header.dataset.direction === 'asc' ? 'desc' : 'asc';
                    header.dataset.direction = sortDirection;

                    const sortedRows = rows.sort((a, b) => {
                        const cellA = a.cells[index].innerText.trim();
                        const cellB = b.cells[index].innerText.trim();

                        return sortDirection === 'asc'
                            ? cellA.localeCompare(cellB, undefined, { numeric: true })
                            : cellB.localeCompare(cellA, undefined, { numeric: true });
                    });

                    tbody.append(...sortedRows);
                });
            }
        });
    };
    initTableSort();

    // ==========================================================================
    // 4. SCROLL TO TOP FLOATING BUTTON
    // ==========================================================================
    const initScrollTopButton = () => {
        const btn = document.createElement('button');
        btn.id = 'scrollTopBtn';
        btn.className = 'btn btn-primary position-fixed shadow border-0';
        btn.style.bottom = '30px';
        btn.style.right = '30px';
        btn.style.zIndex = '1000';
        btn.style.display = 'none';
        btn.style.borderRadius = '50%';
        btn.style.width = '46px';
        btn.style.height = '46px';
        btn.style.backgroundColor = '#0f52ba';
        btn.style.color = '#ffffff';
        btn.innerHTML = '<i class="fa-solid fa-arrow-up"></i>';
        document.body.appendChild(btn);

        window.addEventListener('scroll', () => {
            if (document.body.scrollTop > 250 || document.documentElement.scrollTop > 250) {
                btn.style.display = 'block';
            } else {
                btn.style.display = 'none';
            }
        });

        btn.addEventListener('click', () => {
            window.scrollTo({ top: 0, behavior: 'smooth' });
        });
    };
    initScrollTopButton();

    // ==========================================================================
    // 5. DARK MODE CONFIGURATOR
    // ==========================================================================
    const initDarkMode = () => {
        const topNavActions = document.querySelector('.navbar-custom .ms-auto');
        if (topNavActions) {
            const toggle = document.createElement('button');
            toggle.id = 'themeToggler';
            toggle.className = 'btn btn-sm btn-outline-secondary me-2 border-0';
            toggle.innerHTML = '<i class="fa-solid fa-moon"></i>';
            topNavActions.appendChild(toggle);

            const applyTheme = (isDark) => {
                const root = document.documentElement;
                if (isDark) {
                    root.style.setProperty('--bg-light', '#0f172a');
                    root.style.setProperty('--text-dark', '#f8fafc');
                    root.style.setProperty('--border-color', '#334155');
                    root.style.setProperty('--glass-bg', 'rgba(15, 23, 42, 0.85)');
                    
                    document.querySelectorAll('.card, #sidebar-wrapper, .navbar-custom, footer').forEach(card => {
                        card.style.backgroundColor = '#1e293b';
                        card.style.color = '#f8fafc';
                    });
                } else {
                    root.style.setProperty('--bg-light', '#f8fafc');
                    root.style.setProperty('--text-dark', '#1e293b');
                    root.style.setProperty('--border-color', '#e2e8f0');
                    root.style.setProperty('--glass-bg', 'rgba(255, 255, 255, 0.75)');
                    
                    document.querySelectorAll('.card, #sidebar-wrapper, .navbar-custom, footer').forEach(card => {
                        card.style.backgroundColor = '';
                        card.style.color = '';
                    });
                }
            };

            // Read cache preferences
            if (localStorage.getItem('dashboard-theme') === 'dark') {
                document.body.classList.add('dark-theme-enabled');
                toggle.innerHTML = '<i class="fa-solid fa-sun text-warning"></i>';
                applyTheme(true);
            }

            toggle.addEventListener('click', () => {
                const isCurrentlyDark = document.body.classList.toggle('dark-theme-enabled');
                localStorage.setItem('dashboard-theme', isCurrentlyDark ? 'dark' : 'light');
                toggle.innerHTML = isCurrentlyDark 
                    ? '<i class="fa-solid fa-sun text-warning"></i>' 
                    : '<i class="fa-solid fa-moon"></i>';
                applyTheme(isCurrentlyDark);
            });
        }
    };
    initDarkMode();
});
