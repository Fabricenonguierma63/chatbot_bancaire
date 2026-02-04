// static/js/utils.js

/**
 * Fonctions utilitaires pour le chatbot
 */

// ============================================
// VALIDATION
// ============================================
const validators = {
    email: (email) => {
        const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return re.test(email);
    },

    phone: (phone) => {
        const re = /^(\+?226|0)?[567]\d{7}$/;
        return re.test(phone.replace(/[\s-]/g, ''));
    },

    amount: (amount) => {
        return !isNaN(amount) && amount > 0 && amount < 10000000;
    },

    accountNumber: (account) => {
        return account && account.length >= 10;
    }
};

// ============================================
// FORMATAGE
// ============================================
const formatters = {
    currency: (amount, currency = 'FCFA') => {
        return new Intl.NumberFormat('fr-FR').format(amount) + ' ' + currency;
    },

    date: (dateString, format = 'short') => {
        const date = new Date(dateString);
        
        if (format === 'short') {
            return date.toLocaleDateString('fr-FR');
        } else if (format === 'long') {
            return date.toLocaleDateString('fr-FR', {
                weekday: 'long',
                year: 'numeric',
                month: 'long',
                day: 'numeric'
            });
        } else if (format === 'datetime') {
            return date.toLocaleString('fr-FR');
        }
        
        return date.toLocaleDateString('fr-FR');
    },

    phone: (phone) => {
        // Formater: +226 70 12 34 56
        const clean = phone.replace(/[\s-]/g, '');
        if (clean.startsWith('+226')) {
            return '+226 ' + clean.substring(4).match(/.{1,2}/g).join(' ');
        } else if (clean.startsWith('226')) {
            return '+226 ' + clean.substring(3).match(/.{1,2}/g).join(' ');
        } else {
            return clean.match(/.{1,2}/g).join(' ');
        }
    },

    accountNumber: (account) => {
        // Masquer: BF12****7890
        if (account.length <= 8) return account;
        return account.substring(0, 4) + '****' + account.substring(account.length - 4);
    },

    cardNumber: (card) => {
        // Masquer: ****-****-****-1234
        if (card.length < 4) return '****';
        return '****-****-****-' + card.substring(card.length - 4);
    }
};

// ============================================
// STOCKAGE LOCAL
// ============================================
const storage = {
    set: (key, value) => {
        try {
            localStorage.setItem(key, JSON.stringify(value));
            return true;
        } catch (e) {
            console.error('Erreur de stockage:', e);
            return false;
        }
    },

    get: (key, defaultValue = null) => {
        try {
            const item = localStorage.getItem(key);
            return item ? JSON.parse(item) : defaultValue;
        } catch (e) {
            console.error('Erreur de lecture:', e);
            return defaultValue;
        }
    },

    remove: (key) => {
        try {
            localStorage.removeItem(key);
            return true;
        } catch (e) {
            console.error('Erreur de suppression:', e);
            return false;
        }
    },

    clear: () => {
        try {
            localStorage.clear();
            return true;
        } catch (e) {
            console.error('Erreur de nettoyage:', e);
            return false;
        }
    }
};

// ============================================
// REQUÊTES HTTP
// ============================================
const http = {
    get: async (url) => {
        try {
            const response = await fetch(url, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json'
                }
            });
            return await response.json();
        } catch (error) {
            console.error('Erreur GET:', error);
            throw error;
        }
    },

    post: async (url, data) => {
        try {
            const response = await fetch(url, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(data)
            });
            return await response.json();
        } catch (error) {
            console.error('Erreur POST:', error);
            throw error;
        }
    }
};

// ============================================
// UTILITAIRES DIVERS
// ============================================
const utils = {
    debounce: (func, wait) => {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    },

    throttle: (func, limit) => {
        let inThrottle;
        return function(...args) {
            if (!inThrottle) {
                func.apply(this, args);
                inThrottle = true;
                setTimeout(() => inThrottle = false, limit);
            }
        };
    },

    copyToClipboard: (text) => {
        if (navigator.clipboard) {
            navigator.clipboard.writeText(text).then(() => {
                console.log('✅ Copié dans le presse-papiers');
                return true;
            }).catch(err => {
                console.error('❌ Erreur de copie:', err);
                return false;
            });
        } else {
            // Fallback pour les anciens navigateurs
            const textArea = document.createElement('textarea');
            textArea.value = text;
            document.body.appendChild(textArea);
            textArea.select();
            try {
                document.execCommand('copy');
                document.body.removeChild(textArea);
                return true;
            } catch (err) {
                console.error('❌ Erreur de copie:', err);
                document.body.removeChild(textArea);
                return false;
            }
        }
    },

    generateId: () => {
        return '_' + Math.random().toString(36).substr(2, 9);
    },

    sleep: (ms) => {
        return new Promise(resolve => setTimeout(resolve, ms));
    },

    sanitizeHtml: (text) => {
        const temp = document.createElement('div');
        temp.textContent = text;
        return temp.innerHTML;
    },

    escapeHtml: (text) => {
        const map = {
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            '"': '&quot;',
            "'": '&#039;'
        };
        return text.replace(/[&<>"']/g, m => map[m]);
    }
};

// ============================================
// NOTIFICATIONS
// ============================================
const notify = {
    success: (message, duration = 3000) => {
        showNotification(message, 'success', duration);
    },

    error: (message, duration = 5000) => {
        showNotification(message, 'error', duration);
    },

    warning: (message, duration = 4000) => {
        showNotification(message, 'warning', duration);
    },

    info: (message, duration = 3000) => {
        showNotification(message, 'info', duration);
    }
};

function showNotification(message, type, duration) {
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.textContent = message;
    
    // Styles inline pour les notifications
    Object.assign(notification.style, {
        position: 'fixed',
        top: '20px',
        right: '20px',
        padding: '16px 24px',
        borderRadius: '8px',
        color: 'white',
        fontWeight: '500',
        boxShadow: '0 4px 12px rgba(0,0,0,0.15)',
        zIndex: '10000',
        animation: 'slideInRight 0.3s ease-out',
        maxWidth: '400px'
    });

    // Couleurs selon le type
    const colors = {
        success: '#10b981',
        error: '#ef4444',
        warning: '#f59e0b',
        info: '#3b82f6'
    };
    notification.style.background = colors[type] || colors.info;

    document.body.appendChild(notification);

    setTimeout(() => {
        notification.style.animation = 'slideOutRight 0.3s ease-in';
        setTimeout(() => {
            document.body.removeChild(notification);
        }, 300);
    }, duration);
}

// ============================================
// ANIMATIONS CSS (à ajouter au style)
// ============================================
const style = document.createElement('style');
style.textContent = `
    @keyframes slideInRight {
        from {
            transform: translateX(400px);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }

    @keyframes slideOutRight {
        from {
            transform: translateX(0);
            opacity: 1;
        }
        to {
            transform: translateX(400px);
            opacity: 0;
        }
    }
`;
document.head.appendChild(style);

// ============================================
// EXPORT
// ============================================
window.validators = validators;
window.formatters = formatters;
window.storage = storage;
window.http = http;
window.utils = utils;
window.notify = notify;

console.log('✅ Utilitaires chargés');