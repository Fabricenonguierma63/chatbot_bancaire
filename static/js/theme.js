/**
 * Gestion des thèmes (Clair / Sombre / Auto)
 * Version Admin Dashboard - Sans clignotement
 * Compatible avec admin.js
 */

// ============================================
// APPLICATION IMMÉDIATE DU THÈME (AVANT CHARGEMENT)
// ============================================
(function() {
    const savedTheme = localStorage.getItem('chatbot-theme') || 'light';
    const isDarkMode = window.matchMedia('(prefers-color-scheme: dark)').matches;
    
    if (savedTheme === 'auto') {
        document.documentElement.setAttribute('data-theme', isDarkMode ? 'dark' : 'light');
    } else {
        document.documentElement.setAttribute('data-theme', savedTheme);
    }
    
    console.log('🎨 Thème pré-chargé:', savedTheme);
})();

// ============================================
// DÉTECTION THÈME SYSTÈME
// ============================================
const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)');

// Écouter les changements de thème système
mediaQuery.addEventListener('change', (e) => {
    const currentTheme = localStorage.getItem('chatbot-theme');
    if (currentTheme === 'auto') {
        applySystemTheme(e.matches);
    }
});

function applySystemTheme(isDark) {
    document.documentElement.setAttribute('data-theme', isDark ? 'dark' : 'light');
    console.log('🎨 Thème système appliqué:', isDark ? 'sombre' : 'clair');
}

// ============================================
// GESTIONNAIRE DE THÈME GLOBAL
// ============================================
window.themeManager = {
    /**
     * Charger le thème sauvegardé
     */
    loadTheme: function() {
        const savedTheme = localStorage.getItem('chatbot-theme') || 'light';
        this.setTheme(savedTheme, false);
        return savedTheme;
    },
    
    /**
     * Définir un nouveau thème
     * @param {string} theme - 'light', 'dark', ou 'auto'
     * @param {boolean} saveToStorage - Sauvegarder dans localStorage
     */
    setTheme: function(theme, saveToStorage = true) {
        if (!['light', 'dark', 'auto'].includes(theme)) {
            console.warn('⚠️ Thème invalide:', theme);
            theme = 'light';
        }
        
        // Sauvegarder
        if (saveToStorage) {
            localStorage.setItem('chatbot-theme', theme);
            console.log('💾 Thème sauvegardé:', theme);
        }
        
        // Appliquer
        if (theme === 'auto') {
            applySystemTheme(mediaQuery.matches);
        } else {
            document.documentElement.setAttribute('data-theme', theme);
        }
        
        // Mettre à jour les boutons (si présents)
        this.updateThemeButtons(theme);
        
        console.log('✅ Thème changé:', theme);
    },
    
    /**
     * Mettre à jour l'état visuel des boutons de thème
     * @param {string} theme - Le thème actif
     */
    updateThemeButtons: function(theme) {
        // Pour les boutons simples (ex: page de chat)
        document.querySelectorAll('.theme-btn').forEach(btn => {
            btn.classList.remove('active');
            if (btn.dataset.theme === theme) {
                btn.classList.add('active');
            }
        });
        
        // Pour les options de thème (page paramètres admin)
        document.querySelectorAll('.theme-option').forEach(btn => {
            btn.classList.remove('active');
            if (btn.dataset.theme === theme) {
                btn.classList.add('active');
            }
        });
    },
    
    /**
     * Obtenir le thème actuel
     * @returns {string} - 'light', 'dark', ou 'auto'
     */
    getCurrentTheme: function() {
        return localStorage.getItem('chatbot-theme') || 'light';
    },
    
    /**
     * Obtenir le thème effectif (résolu si auto)
     * @returns {string} - 'light' ou 'dark'
     */
    getEffectiveTheme: function() {
        const saved = this.getCurrentTheme();
        if (saved === 'auto') {
            return mediaQuery.matches ? 'dark' : 'light';
        }
        return saved;
    },
    
    /**
     * Basculer entre clair et sombre (ignore auto)
     */
    toggleTheme: function() {
        const current = this.getEffectiveTheme();
        const newTheme = current === 'light' ? 'dark' : 'light';
        this.setTheme(newTheme, true);
        return newTheme;
    }
};

// ============================================
// INITIALISATION AU CHARGEMENT
// ============================================
document.addEventListener('DOMContentLoaded', () => {
    console.log('🎨 Initialisation thème manager...');
    
    // Charger le thème
    const currentTheme = window.themeManager.loadTheme();
    console.log('✅ Thème actif:', currentTheme);
    
    // Détecter changements système en temps réel
    mediaQuery.addEventListener('change', (e) => {
        const savedTheme = localStorage.getItem('chatbot-theme');
        if (savedTheme === 'auto') {
            console.log('🔄 Changement thème système détecté');
            applySystemTheme(e.matches);
        }
    });
});

// ============================================
// FONCTIONS UTILITAIRES
// ============================================

/**
 * Obtenir les couleurs du thème actuel
 * @returns {Object} - Objet contenant les variables CSS du thème
 */
function getCurrentThemeColors() {
    const root = document.documentElement;
    const computedStyle = getComputedStyle(root);
    
    return {
        primary: computedStyle.getPropertyValue('--primary-color').trim(),
        secondary: computedStyle.getPropertyValue('--secondary-color').trim(),
        background: computedStyle.getPropertyValue('--bg-primary').trim(),
        text: computedStyle.getPropertyValue('--text-primary').trim(),
        border: computedStyle.getPropertyValue('--border-color').trim()
    };
}

/**
 * Vérifier si le mode sombre est actif
 * @returns {boolean}
 */
function isDarkModeActive() {
    return window.themeManager.getEffectiveTheme() === 'dark';
}

// Export pour utilisation globale
window.getCurrentThemeColors = getCurrentThemeColors;
window.isDarkModeActive = isDarkModeActive;

console.log('✅ Theme.js chargé et prêt');