/**
 * TRIAGEIQ Global Application Controller
 * Provides shared utilities, Bootstrap component initializations,
 * dynamic notification toasts, secure password toggles, and Fetch API wrappers.
 */

// Global context hooks for pages to consume
window.TRIAGEIQ = {};

document.addEventListener('DOMContentLoaded', () => {
    // ==========================================================================
    // 1. BOOTSTRAP 5 COMPONENT INITIALIZATIONS
    // ==========================================================================
    const initBootstrapComponents = () => {
        // Initialize tooltips
        const tooltips = document.querySelectorAll('[data-bs-toggle="tooltip"]');
        tooltips.forEach(t => new bootstrap.Tooltip(t));

        // Initialize popovers
        const popovers = document.querySelectorAll('[data-bs-toggle="popover"]');
        popovers.forEach(p => new bootstrap.Popover(p));
    };
    initBootstrapComponents();

    // ==========================================================================
    // 2. FLASH MESSAGE AUTO-HIDE
    // ==========================================================================
    const initAlertAutoHide = () => {
        const alerts = document.querySelectorAll('.alert');
        alerts.forEach(alert => {
            // Keep critical alerts visible, auto-close success or minor notes
            if (!alert.classList.contains('alert-danger') && !alert.classList.contains('alert-warning')) {
                setTimeout(() => {
                    const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
                    if (bsAlert) {
                        bsAlert.close();
                    }
                }, 5000); // closes alerts automatically after 5 seconds
            }
        });
    };
    initAlertAutoHide();

    // ==========================================================================
    // 3. STICKY NAVBAR SCROLL EVENT
    // ==========================================================================
    const initStickyNavbar = () => {
        const navbar = document.querySelector('.navbar-custom');
        if (navbar) {
            window.addEventListener('scroll', () => {
                if (window.scrollY > 15) {
                    navbar.classList.add('shadow-sm', 'border-bottom-0');
                } else {
                    navbar.classList.remove('shadow-sm', 'border-bottom-0');
                }
            });
        }
    };
    initStickyNavbar();

    // ==========================================================================
    // 4. ACTIVE NAVIGATION LINK IDENTIFICATION
    // ==========================================================================
    const highlightActiveNav = () => {
        const path = window.location.pathname;
        const navLinks = document.querySelectorAll('#sidebar-wrapper .list-group-item');
        navLinks.forEach(link => {
            const href = link.getAttribute('href');
            if (href && path === href) {
                link.classList.add('active');
            } else {
                link.classList.remove('active');
            }
        });
    };
    highlightActiveNav();

    // ==========================================================================
    // 5. SESSION TIMEOUT PLACEHOLDER WARNING
    // ==========================================================================
    const initSessionTimer = () => {
        // Warning triggers after 25 minutes of inactivity (1500 seconds)
        const timeoutSeconds = 1500;
        let inactivityTimer;

        const warnUser = () => {
            console.warn("TRIAGEIQ Warning: Your session is about to expire due to inactivity.");
            window.TRIAGEIQ.showToast("Your secure clinical session will time out soon. Refresh to stay signed in.", "warning");
        };

        const resetTimer = () => {
            clearTimeout(inactivityTimer);
            inactivityTimer = setTimeout(warnUser, timeoutSeconds * 1000);
        };

        // Reset timer on active human interactions
        window.addEventListener('mousemove', resetTimer);
        window.addEventListener('keypress', resetTimer);
        resetTimer();
    };
    initSessionTimer();

    // ==========================================================================
    // 6. ACCESSIBILITY IMPROVEMENTS
    // ==========================================================================
    const improveAccessibility = () => {
        // Automatically inject focus indicators on tab presses
        document.body.addEventListener('keyup', (e) => {
            if (e.key === 'Tab') {
                document.body.classList.add('user-tabbing');
            }
        });
        document.body.addEventListener('mousedown', () => {
            document.body.classList.remove('user-tabbing');
        });
    };
    improveAccessibility();
});

// ==========================================================================
// 7. PASSWORD SHOW / HIDE GLOBALS (CALLED BY LOGIN.HTML)
// ==========================================================================
window.togglePasswordVisibility = (inputId, iconId) => {
    const passwordInput = document.getElementById(inputId);
    const toggleIcon = document.getElementById(iconId);

    if (passwordInput && toggleIcon) {
        if (passwordInput.type === "password") {
            passwordInput.type = "text";
            toggleIcon.classList.remove("fa-eye");
            toggleIcon.classList.add("fa-eye-slash");
        } else {
            passwordInput.type = "password";
            toggleIcon.classList.remove("fa-eye-slash");
            toggleIcon.classList.add("fa-eye");
        }
    }
};

// ==========================================================================
// 8. DYNAMIC TOAST CONTAINER & MESSAGES
// ==========================================================================
window.TRIAGEIQ.showToast = (message, type = 'info') => {
    let container = document.getElementById('toastContainer');
    if (!container) {
        container = document.createElement('div');
        container.id = 'toastContainer';
        container.className = 'toast-container position-fixed bottom-0 end-0 p-3';
        container.style.zIndex = '9999';
        document.body.appendChild(container);
    }

    // Dynamic coloring based on types
    const bgClasses = {
        success: 'bg-success text-white',
        danger: 'bg-danger text-white',
        warning: 'bg-warning text-dark',
        info: 'bg-primary text-white'
    };

    const bgClass = bgClasses[type] || bgClasses.info;
    const toastId = `toast_${Date.now()}`;

    const toastHTML = `
        <div id="${toastId}" class="toast align-items-center ${bgClass} border-0 shadow" role="alert" aria-live="assertive" aria-atomic="true">
            <div class="d-flex">
                <div class="toast-body">
                    <i class="fa-solid fa-bell me-2"></i> ${message}
                </div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>
            </div>
        </div>
    `;

    container.insertAdjacentHTML('beforeend', toastHTML);
    const toastElement = document.getElementById(toastId);
    
    if (toastElement) {
        const bsToast = new bootstrap.Toast(toastElement, { delay: 4000 });
        bsToast.show();
        // Remove from DOM on close
        toastElement.addEventListener('hidden.bs.toast', () => {
            toastElement.remove();
        });
    }
};

// ==========================================================================
// 9. CLIENT FORM REUSABLE VERIFICATION
// ==========================================================================
window.TRIAGEIQ.validateForm = (formElement) => {
    if (!formElement) return false;
    
    let isValid = formElement.checkValidity();
    formElement.classList.add('was-validated');
    
    return isValid;
};

// ==========================================================================
// 10. REUSABLE API REQUEST HELPER (FETCH WRAPPER)
// ==========================================================================
window.TRIAGEIQ.api = async (url, options = {}) => {
    const defaultHeaders = {
        'Content-Type': 'application/json',
        'X-Requested-With': 'XMLHttpRequest'
    };

    options.headers = {
        ...defaultHeaders,
        ...options.headers
    };

    if (options.body && typeof options.body === 'object') {
        options.body = JSON.stringify(options.body);
    }

    try {
        const response = await fetch(url, options);
        if (!response.ok) {
            const errBody = await response.json().catch(() => ({}));
            throw new Error(errBody.message || `API server returned error status: ${response.status}`);
        }
        return await response.json();
    } catch (err) {
        console.error("TRIAGEIQ API Error:", err);
        throw err;
    }
};

// ==========================================================================
// 11. CONFIRMATION UTILITY ACTIONS
// ==========================================================================
window.TRIAGEIQ.confirmDelete = (recordLabel = "this record") => {
    return confirm(`Are you sure you want to permanently delete ${recordLabel}? This action is irreversible.`);
};
