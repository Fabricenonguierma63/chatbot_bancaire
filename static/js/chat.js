/**
 * Chatbot Bancaire - Client JavaScript
 * Version 4.6 - SESSION PERSISTANTE + POLLING MESSAGES
 */

// ============================================
// VARIABLES GLOBALES
// ============================================
let sessionToken = null;
let currentMessageId = null;
let isTyping = false;
let clientId = null;
let messageCount = 0;
let sessionStartTime = Date.now();
let sessionDurationInterval = null;

// Variables polling
let pollingInterval = null;
let lastMessageId = null;
let isPolling = false;

// ============================================
// CONSTANTES
// ============================================
const SESSION_STORAGE_KEY = 'bankbot_session_token';
const SESSION_TIMEOUT_MS = 24 * 60 * 60 * 1000; // 24 heures

// ============================================
// FONCTION POUR CRÉER LA TÊTE DU ROBOT
// ============================================
function createMiniRobotHead() {
    return `
        <div class="mini-robot-head">
            <div class="mini-antenna"></div>
            <div class="mini-ears">
                <div class="mini-ear left"></div>
                <div class="mini-ear right"></div>
            </div>
            <div class="mini-face">
                <div class="mini-eyes">
                    <div class="mini-eye"></div>
                    <div class="mini-eye"></div>
                </div>
                <div class="mini-mouth"></div>
            </div>
        </div>
    `;
}

// ============================================
// GESTION SIDEBAR GAUCHE
// ============================================

function toggleLeftSidebar() {
    const sidebar = document.getElementById('leftSidebar');
    if (!sidebar) return;
    
    if (window.innerWidth > 768) {
        sidebar.classList.toggle('collapsed');
        const isCollapsed = sidebar.classList.contains('collapsed');
        localStorage.setItem('sidebar-collapsed', isCollapsed ? 'true' : 'false');
    } else {
        sidebar.classList.toggle('mobile-open');
        const overlay = document.getElementById('sidebarOverlay');
        if (overlay) overlay.classList.toggle('active');
    }
}

function closeSidebarMobile() {
    const sidebar = document.getElementById('leftSidebar');
    const overlay = document.getElementById('sidebarOverlay');
    
    if (sidebar) sidebar.classList.remove('mobile-open');
    if (overlay) overlay.classList.remove('active');
}

function toggleUserDropdown() {
    const dropdown = document.getElementById('userDropdown');
    const profile = document.querySelector('.user-profile');
    
    if (dropdown && profile) {
        dropdown.classList.toggle('active');
        profile.classList.toggle('active');
    }
}

function setActivePage(page) {
    document.querySelectorAll('.nav-link').forEach(link => {
        link.classList.remove('active');
        if (link.getAttribute('data-page') === page) {
            link.classList.add('active');
        }
    });
}

function loadSidebarState() {
    const sidebar = document.getElementById('leftSidebar');
    if (!sidebar) return;
    
    const isCollapsed = localStorage.getItem('sidebar-collapsed') === 'true';
    if (isCollapsed && window.innerWidth > 768) {
        sidebar.classList.add('collapsed');
    }
}

function updateSidebarUserName(name) {
    const sidebarUserName = document.getElementById('sidebarUserName');
    if (sidebarUserName) {
        const shortName = name.length > 18 ? name.substring(0, 18) + '...' : name;
        sidebarUserName.textContent = shortName;
    }
}

function initLeftSidebar() {
    loadSidebarState();
    
    document.querySelectorAll('.nav-link').forEach(link => {
        link.addEventListener('click', (e) => {
            const page = link.getAttribute('data-page');
            
            if (page === 'home') {
                e.preventDefault();
                setActivePage('home');
                
                if (window.innerWidth <= 768) {
                    closeSidebarMobile();
                }
            }
        });
        
        const navText = link.querySelector('.nav-text');
        if (navText) {
            link.setAttribute('data-tooltip', navText.textContent);
        }
    });
    
    document.addEventListener('click', (e) => {
        const dropdown = document.getElementById('userDropdown');
        const profile = document.querySelector('.user-profile');
        
        if (dropdown && profile) {
            if (!profile.contains(e.target) && !dropdown.contains(e.target)) {
                dropdown.classList.remove('active');
                profile.classList.remove('active');
            }
        }
    });
    
    window.addEventListener('resize', () => {
        const sidebar = document.getElementById('leftSidebar');
        const overlay = document.getElementById('sidebarOverlay');
        
        if (window.innerWidth > 768) {
            if (sidebar) sidebar.classList.remove('mobile-open');
            if (overlay) overlay.classList.remove('active');
        }
    });
}

// ============================================
// GESTION PERSISTANTE DES SESSIONS
// ============================================

function saveSessionToken(token) {
    if (!token) return;
    
    const sessionData = {
        token: token,
        timestamp: Date.now(),
        clientId: clientId
    };
    
    localStorage.setItem(SESSION_STORAGE_KEY, JSON.stringify(sessionData));
    console.log('💾 Session sauvegardée:', token.substring(0, 8) + '...');
}

function loadSessionToken() {
    try {
        const data = localStorage.getItem(SESSION_STORAGE_KEY);
        if (!data) return null;
        
        const sessionData = JSON.parse(data);
        const age = Date.now() - sessionData.timestamp;
        
        // Vérifier si la session n'est pas expirée (24h)
        if (age > SESSION_TIMEOUT_MS) {
            console.log('⏰ Session expirée (> 24h), suppression...');
            clearSessionToken();
            return null;
        }
        
        console.log('📂 Session chargée depuis localStorage:', sessionData.token.substring(0, 8) + '...');
        return sessionData.token;
    } catch (error) {
        console.error('❌ Erreur chargement session:', error);
        return null;
    }
}

function clearSessionToken() {
    localStorage.removeItem(SESSION_STORAGE_KEY);
    sessionToken = null;
    console.log('🗑️ Session effacée');
}

async function verifySessionValid(token) {
    if (!token) return false;
    
    try {
        const response = await fetch('/api/chat/session/info', {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
                'X-Session-Token': token
            }
        });
        
        if (!response.ok) return false;
        
        const data = await response.json();
        return data.success && data.data.statut === 'ouverte';
    } catch (error) {
        console.error('❌ Erreur vérification session:', error);
        return false;
    }
}

// ============================================
// INITIALISATION
// ============================================
window.onload = async function() {
    console.log('🚀 Initialisation du chatbot v4.6 - SESSION PERSISTANTE + POLLING...');
    
    // Charger le thème sauvegardé
    if (window.themeManager) {
        window.themeManager.loadTheme();
    }
    
    // Initialiser la sidebar gauche
    initLeftSidebar();
    
    // Charger les infos utilisateur
    await loadUserInfo();
    
    // Modifier le message de bienvenue
    const welcomeMessage = document.querySelector('.chat-messages .message.bot');
    if (welcomeMessage) {
        const botAvatar = welcomeMessage.querySelector('.message-avatar.bot-avatar');
        if (botAvatar) {
            botAvatar.innerHTML = createMiniRobotHead();
        }
    }
    
    // Initialiser l'heure de bienvenue
    const welcomeTime = document.getElementById('welcomeTime');
    if (welcomeTime) {
        welcomeTime.textContent = getCurrentTime();
    }
    
    // Charger ou créer session
    sessionToken = loadSessionToken();
    
    if (sessionToken) {
        // Vérifier si la session est toujours valide côté serveur
        const isValid = await verifySessionValid(sessionToken);
        
        if (isValid) {
            console.log('✅ Session existante valide, réutilisation');
            startMessagePolling(); // Démarrer le polling
        } else {
            console.log('⚠️ Session expirée côté serveur, création nouvelle session...');
            clearSessionToken();
            await createSession();
        }
    } else {
        // Aucune session sauvegardée, en créer une nouvelle
        await createSession();
    }
    
    // Configurer les événements
    setupEventListeners();
    
    // Démarrer le compteur de durée
    startSessionTimer();
    
    // Initialiser le système de feedback
    initFeedbackSystem();
    
    // Focus sur l'input
    const chatInput = document.getElementById('chatInput');
    if (chatInput) {
        chatInput.focus();
    }
};

// ============================================
// CHARGEMENT INFO UTILISATEUR
// ============================================
async function loadUserInfo() {
    try {
        const response = await fetch('/auth/me');
        if (response.ok) {
            const data = await response.json();
            if (data.success) {
                clientId = data.user.id;
                const userName = `${data.user.prenom || ''} ${data.user.nom || ''}`.trim() || 'Utilisateur';
                const userEmail = data.user.email || '';
                
                const userNameEl = document.getElementById('userName');
                const userEmailEl = document.getElementById('userEmail');
                
                if (userNameEl) userNameEl.textContent = userName;
                if (userEmailEl) userEmailEl.textContent = userEmail;
                
                updateSidebarUserName(userName);
                
                console.log('✅ Utilisateur connecté:', userEmail);
            }
        } else {
            window.location.href = '/auth/login';
        }
    } catch (error) {
        console.error('❌ Erreur chargement utilisateur:', error);
        showError('Impossible de charger les informations utilisateur');
    }
}

// ============================================
// GESTION DE SESSION
// ============================================
async function createSession() {
    try {
        const response = await fetch('/api/chat/session/create', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                client_id: clientId
            })
        });

        const data = await response.json();
        
        if (data.success) {
            sessionToken = data.data.session_token;
            saveSessionToken(sessionToken);
            console.log('✅ Session créée et sauvegardée:', sessionToken.substring(0, 8) + '...');
            
            // Démarrer le polling des messages
            startMessagePolling();
        } else {
            showError('Erreur lors de la création de la session');
        }
    } catch (error) {
        console.error('❌ Erreur création session:', error);
        showError('Impossible de se connecter au serveur');
    }
}

async function endSession() {
    if (!sessionToken) return;
    
    try {
        await fetch('/api/chat/session/end', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ session_token: sessionToken })
        });
        
        clearSessionToken();
        console.log('✅ Session fermée et effacée');
    } catch (error) {
        console.warn('⚠️ Erreur fermeture session:', error);
    }
}

// ============================================
// SYSTÈME DE POLLING POUR RECEVOIR MESSAGES ADMIN
// ============================================

/**
 * Démarrer le polling des nouveaux messages
 */
function startMessagePolling() {
    // Arrêter l'ancien polling si existe
    if (pollingInterval) {
        clearInterval(pollingInterval);
    }
    
    isPolling = true;
    
    // Vérifier les nouveaux messages toutes les 3 secondes
    pollingInterval = setInterval(async () => {
        if (!sessionToken || !isPolling) {
            return;
        }
        await checkNewMessages();
    }, 3000);
    
    console.log('✅ Polling des messages démarré (vérification toutes les 3s)');
}

/**
 * Arrêter le polling des messages
 */
function stopMessagePolling() {
    if (pollingInterval) {
        clearInterval(pollingInterval);
        pollingInterval = null;
        isPolling = false;
        console.log('🛑 Polling des messages arrêté');
    }
}

/**
 * Vérifier s'il y a de nouveaux messages depuis le serveur
 */
async function checkNewMessages() {
    if (!sessionToken) {
        return;
    }
    
    try {
        const response = await fetch('/api/chat/messages/new', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                session_token: sessionToken,
                after_message_id: lastMessageId || 0
            })
        });
        
        if (!response.ok) {
            console.warn('⚠️ Erreur polling:', response.status);
            return;
        }
        
        const data = await response.json();
        
        if (data.success && data.messages && data.messages.length > 0) {
            console.log(`📨 ${data.messages.length} nouveau(x) message(s) reçu(s) du serveur`);
            
            // Afficher les nouveaux messages
            data.messages.forEach(msg => {
                // Afficher seulement les messages bot/admin (pas les messages user)
                if (msg.source === 'bot' || msg.source === 'admin') {
                    displayNewMessage(msg);
                    lastMessageId = msg.message_id;
                }
            });
        }
    } catch (error) {
        console.error('❌ Erreur vérification nouveaux messages:', error);
    }
}

/**
 * Afficher un nouveau message reçu du serveur
 */
function displayNewMessage(msg) {
    const messagesContainer = document.getElementById('chatMessages');
    if (!messagesContainer) return;
    
    // Vérifier que le message n'existe pas déjà
    const existingMessages = messagesContainer.querySelectorAll('.message');
    const messageTexts = Array.from(existingMessages).map(m => 
        m.querySelector('.message-content')?.textContent.trim()
    );
    
    if (messageTexts.some(text => text.includes(msg.message_texte))) {
        console.log('⏭️ Message déjà affiché, ignoré');
        return;
    }
    
    // Afficher le message
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message bot';
    messageDiv.setAttribute('data-message-id', msg.message_id);

    const avatarContent = msg.source === 'admin' 
        ? '<div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); width: 40px; height: 40px; border-radius: 50%; display: flex; align-items: center; justify-content: center; color: white; font-weight: bold;">👤</div>'
        : createMiniRobotHead();

    const sourceLabel = msg.source === 'admin' 
        ? '<div class="message-time" style="color: #667eea; font-weight: 600;">👤 Conseiller</div>'
        : '';

    const formattedText = msg.message_texte.replace(/\n/g, '<br>');

    messageDiv.innerHTML = `
        <div class="message-avatar bot-avatar">
            ${avatarContent}
        </div>
        <div class="message-content">
            ${formattedText}
            ${sourceLabel}
            <div class="message-time">${formatMessageTime(msg.date_message)}</div>
        </div>
    `;

    messagesContainer.appendChild(messageDiv);
    scrollToBottom();
    
    // Animation d'entrée
    messageDiv.style.opacity = '0';
    messageDiv.style.transform = 'translateY(10px)';
    requestAnimationFrame(() => {
        messageDiv.style.transition = 'opacity 0.3s ease, transform 0.3s ease';
        messageDiv.style.opacity = '1';
        messageDiv.style.transform = 'translateY(0)';
    });
    
    // Notification sonore (optionnel)
    playNotificationSound();
}

/**
 * Formater la date d'un message
 */
function formatMessageTime(dateString) {
    if (!dateString) return getCurrentTime();
    
    try {
        const date = new Date(dateString);
        return date.toLocaleTimeString('fr-FR', { 
            hour: '2-digit', 
            minute: '2-digit' 
        });
    } catch (e) {
        return getCurrentTime();
    }
}

/**
 * Jouer un son de notification (optionnel)
 */
function playNotificationSound() {
    // Son simple généré par Web Audio API
    try {
        const audioContext = new (window.AudioContext || window.webkitAudioContext)();
        const oscillator = audioContext.createOscillator();
        const gainNode = audioContext.createGain();
        
        oscillator.connect(gainNode);
        gainNode.connect(audioContext.destination);
        
        oscillator.frequency.value = 800;
        oscillator.type = 'sine';
        
        gainNode.gain.setValueAtTime(0.1, audioContext.currentTime);
        gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.1);
        
        oscillator.start(audioContext.currentTime);
        oscillator.stop(audioContext.currentTime + 0.1);
    } catch (e) {
        // Ignorer les erreurs audio
    }
}

// ============================================
// FERMETURE AUTOMATIQUE SESSION
// ============================================

window.addEventListener('beforeunload', () => {
    // Arrêter le polling
    stopMessagePolling();
    
    if (sessionToken) {
        console.log('🔒 Fermeture de la session avant départ...');
        
        const data = JSON.stringify({ session_token: sessionToken });
        
        if (navigator.sendBeacon) {
            const blob = new Blob([data], { type: 'application/json' });
            navigator.sendBeacon('/api/chat/session/end', blob);
        }
        
        clearSessionToken();
    }
});

// ============================================
// ÉVÉNEMENTS
// ============================================
function setupEventListeners() {
    const input = document.getElementById('chatInput');
    if (input) {
        input.addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                sendMessage();
            }
        });
        
        input.addEventListener('input', (e) => {
            const sendBtn = document.getElementById('sendButton');
            if (sendBtn) {
                sendBtn.disabled = !e.target.value.trim();
            }
        });
    }
    
    const sendButton = document.getElementById('sendButton');
    if (sendButton) {
        sendButton.addEventListener('click', sendMessage);
    }
}

// ============================================
// ENVOI DE MESSAGES
// ============================================
async function sendMessage() {
    const input = document.getElementById('chatInput');
    if (!input) return;
    
    const message = input.value.trim();

    if (!message || isTyping) return;

    // Vérifier session valide avant envoi
    if (!sessionToken) {
        console.warn('⚠️ Aucune session, tentative de création...');
        await createSession();
        
        if (!sessionToken) {
            showError('Impossible de créer une session. Veuillez rafraîchir la page.');
            return;
        }
    }

    input.disabled = true;
    const sendButton = document.getElementById('sendButton');
    if (sendButton) {
        sendButton.disabled = true;
    }

    addMessage(message, 'user');
    input.value = '';

    showTypingIndicator();
    isTyping = true;

    try {
        const response = await fetch('/api/chat/message', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                session_token: sessionToken,
                message: message,
                client_id: clientId
            })
        });

        const data = await response.json();

        hideTypingIndicator();
        isTyping = false;

        if (data.success) {
            const botResponse = data.data.reponse;
            const intention = data.data.intention;
            const confiance = data.data.confiance;
            
            if (data.data.message_id) {
                currentMessageId = data.data.message_id;
            }
            
            addMessage(botResponse, 'bot', intention, confiance);
            
            messageCount += 2;
            updateMessageCount();
            
            if (window.feedbackSystem && window.feedbackSystem.checkTrigger) {
                window.feedbackSystem.checkTrigger();
            }
        } else {
            // Gérer session invalide
            if (data.error && data.error.includes('Session')) {
                console.warn('⚠️ Session invalide, recréation...');
                clearSessionToken();
                await createSession();
                showError('Session expirée. Veuillez renvoyer votre message.');
            } else {
                showError(data.error || 'Erreur lors de l\'envoi du message');
            }
            
            addMessage("Désolé, une erreur s'est produite. Veuillez réessayer.", 'bot');
        }
    } catch (error) {
        hideTypingIndicator();
        isTyping = false;
        console.error('❌ Erreur:', error);
        showError('Erreur de connexion au serveur');
        addMessage("Désolé, je ne peux pas me connecter au serveur.", 'bot');
    } finally {
        input.disabled = false;
        if (sendButton) {
            sendButton.disabled = false;
        }
        input.focus();
    }
}

function sendQuickMessage(message) {
    const input = document.getElementById('chatInput');
    if (input) {
        input.value = message;
        sendMessage();
    }
}

// ============================================
// AFFICHAGE MESSAGES
// ============================================
function addMessage(text, sender, intention = null, confiance = null) {
    const messagesContainer = document.getElementById('chatMessages');
    if (!messagesContainer) return;
    
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${sender}`;

    const avatarClass = sender === 'user' ? '' : 'bot-avatar';
    const avatarContent = sender === 'user' 
        ? '<img src="/static/images/user-avatar.png" alt="User">'
        : createMiniRobotHead();
    
    let debugInfo = '';
    if (intention && confiance !== null) {
        const confiancePercent = (confiance * 100).toFixed(1);
        const confianceColor = confiance > 0.7 ? 'var(--success-color)' : 
                               confiance > 0.5 ? 'var(--warning-color)' : 
                               'var(--error-color)';
        
    }

    const formattedText = text.replace(/\n/g, '<br>');

    messageDiv.innerHTML = `
        <div class="message-avatar ${avatarClass}">
            ${avatarContent}
        </div>
        <div class="message-content">
            ${formattedText}
            ${debugInfo}
            <div class="message-time">${getCurrentTime()}</div>
        </div>
    `;

    messagesContainer.appendChild(messageDiv);
    
    if (sender === 'bot' && window.feedbackSystem && window.feedbackSystem.addQuickButtons && currentMessageId) {
        setTimeout(() => {
            window.feedbackSystem.addQuickButtons(messageDiv, currentMessageId);
        }, 100);
    }
    
    scrollToBottom();
    
    messageDiv.style.opacity = '0';
    requestAnimationFrame(() => {
        messageDiv.style.transition = 'opacity 0.3s';
        messageDiv.style.opacity = '1';
    });
}

// ============================================
// INDICATEUR DE FRAPPE
// ============================================
function showTypingIndicator() {
    const indicator = document.getElementById('typingIndicator');
    if (indicator) {
        indicator.classList.add('active');
        scrollToBottom();
    }
}

function hideTypingIndicator() {
    const indicator = document.getElementById('typingIndicator');
    if (indicator) {
        indicator.classList.remove('active');
    }
}

// ============================================
// GESTION THÈME
// ============================================
function setTheme(theme) {
    if (window.themeManager) {
        window.themeManager.setTheme(theme);
        document.body.style.transition = 'background-color 0.3s ease, color 0.3s ease';
        console.log('🎨 Thème changé:', theme);
    }
}

function toggleThemePanel() {
    const panel = document.getElementById('themePanel');
    if (!panel) return;
    
    const menuItem = panel.closest('.menu-item');
    
    panel.classList.toggle('active');
    if (menuItem) {
        menuItem.classList.toggle('active');
    }
}

// ============================================
// MENU MOBILE
// ============================================
function toggleMobileMenu() {
    const sidebarRight = document.getElementById('sidebar');
    if (sidebarRight) {
        sidebarRight.classList.toggle('mobile-open');
    }
}

// ============================================
// HISTORIQUE
// ============================================
function showHistory() {
    const modal = document.getElementById('historyModal');
    if (modal) {
        modal.classList.add('active');
        loadHistory();
    }
}

async function loadHistory() {
    const historyList = document.getElementById('historyList');
    if (!historyList) return;
    
    historyList.innerHTML = '<p class="empty-state">Chargement...</p>';
    
    try {
        const response = await fetch('/api/chat/history');
        const data = await response.json();
        
        if (data.success && data.data.length > 0) {
            historyList.innerHTML = data.data.map(conv => `
                <div class="history-item">
                    <div class="history-date">${formatDate(conv.date_debut)}</div>
                    <div class="history-messages">${conv.message_count} messages</div>
                    <button onclick="loadConversation('${conv.session_id}')">Charger</button>
                </div>
            `).join('');
        } else {
            historyList.innerHTML = '<p class="empty-state">Aucune conversation précédente</p>';
        }
    } catch (error) {
        console.error('❌ Erreur chargement historique:', error);
        historyList.innerHTML = '<p class="empty-state">Erreur de chargement</p>';
    }
}

function closeModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.remove('active');
    }
}

// ============================================
// PARAMÈTRES & AIDE
// ============================================
function showSettings() {
    alert('⚙️ Paramètres - Fonctionnalité à venir !');
}

function showHelp() {
    alert('❓ Aide - Fonctionnalité à venir !\n\nCommandes disponibles:\n• Mon solde\n• Mes transactions\n• Bloquer ma carte\n• Signaler une fraude');
}

// ============================================
// DÉCONNEXION
// ============================================
async function logout() {
    if (!confirm('Voulez-vous vraiment vous déconnecter ?')) {
        return;
    }
    
    try {
        // 1. Fermer la session de chat
        await endSession();
        
        // 2. Déconnecter l'utilisateur
        const response = await fetch('/auth/logout', {
            method: 'POST'
        });
        
        if (response.ok) {
            console.log('✅ Déconnexion réussie');
            window.location.href = '/auth/login';
        } else {
            showError('Erreur lors de la déconnexion');
        }
    } catch (error) {
        console.error('❌ Erreur déconnexion:', error);
        showError('Impossible de se déconnecter');
    }
}

// ============================================
// STATISTIQUES SESSION
// ============================================
function updateMessageCount() {
    const messageCountEl = document.getElementById('messageCount');
    const historyCountEl = document.getElementById('historyCount');
    
    if (messageCountEl) messageCountEl.textContent = messageCount;
    if (historyCountEl) historyCountEl.textContent = messageCount;
}

function startSessionTimer() {
    sessionDurationInterval = setInterval(() => {
        const elapsed = Math.floor((Date.now() - sessionStartTime) / 1000);
        const minutes = Math.floor(elapsed / 60);
        const seconds = elapsed % 60;
        
        const durationEl = document.getElementById('sessionDuration');
        if (durationEl) {
            durationEl.textContent = `${minutes}:${seconds.toString().padStart(2, '0')}`;
        }
    }, 1000);
}

// ============================================
// FONCTIONNALITÉS FEEDBACK
// ============================================
function openFeedbackModal() {
    console.log('🎯 Tentative d\'ouverture du modal feedback...');
    
    if (window.feedbackSystem && typeof window.feedbackSystem.show === 'function') {
        console.log('✅ Appel de feedbackSystem.show()');
        window.feedbackSystem.show();
    } else {
        console.error('❌ feedbackSystem.show() non disponible');
        console.log('État de feedbackSystem:', window.feedbackSystem);
        alert('⚠️ Système de feedback en cours de chargement. Veuillez réessayer dans un instant.');
    }
}

function initFeedbackSystem() {
    console.log('🔍 Vérification du système de feedback...');
    
    if (window.feedbackSystem) {
        console.log('✅ Système de feedback initialisé');
        console.log('📋 Méthodes disponibles:', Object.keys(window.feedbackSystem));
        
        const requiredMethods = ['show', 'close', 'addQuickButtons', 'checkTrigger'];
        const missingMethods = requiredMethods.filter(method => typeof window.feedbackSystem[method] !== 'function');
        
        if (missingMethods.length > 0) {
            console.warn('⚠️ Méthodes manquantes:', missingMethods);
        }
    } else {
        console.warn('⚠️ Système de feedback non trouvé, tentative de rechargement...');
        
        setTimeout(() => {
            if (!window.feedbackSystem) {
                console.error('❌ Impossible de charger le système de feedback après 2 secondes');
            } else {
                console.log('✅ Système de feedback chargé avec succès (rechargement)');
            }
        }, 2000);
    }
}

// ============================================
// UTILITAIRES
// ============================================
function scrollToBottom() {
    const messagesContainer = document.getElementById('chatMessages');
    if (messagesContainer) {
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
    }
}

function getCurrentTime() {
    const now = new Date();
    return now.toLocaleTimeString('fr-FR', { 
        hour: '2-digit', 
        minute: '2-digit' 
    });
}

function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('fr-FR', {
        day: '2-digit',
        month: '2-digit',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}

function showError(message) {
    const errorDiv = document.getElementById('errorMessage');
    if (errorDiv) {
        errorDiv.textContent = '⚠️ ' + message;
        errorDiv.classList.add('active');

        setTimeout(() => {
            errorDiv.classList.remove('active');
        }, 5000);
    }
}

// ============================================
// EXPORT POUR DEBUGGING
// ============================================
window.chatbot = {
    sessionToken: () => sessionToken,
    clientId: () => clientId,
    messageCount: () => messageCount,
    currentMessageId: () => currentMessageId,
    sendMessage: sendMessage,
    logout: logout,
    setTheme: setTheme,
    toggleLeftSidebar: toggleLeftSidebar,
    toggleUserDropdown: toggleUserDropdown,
    openFeedbackModal: openFeedbackModal,
    clearSession: clearSessionToken,
    
    // Fonctions polling
    startPolling: startMessagePolling,
    stopPolling: stopMessagePolling,
    isPolling: () => isPolling,
    lastMessageId: () => lastMessageId,
    
    version: '4.6.0-PERSISTENT-SESSION-POLLING'
};

console.log('✅ Chatbot v4.6 initialisé - SESSION PERSISTANTE + POLLING ACTIVÉ');