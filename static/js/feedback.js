/**
 * Système de Feedback Utilisateur - Version avec Images
 * feedback.js
 */

// ============================================
// VARIABLES GLOBALES FEEDBACK
// ============================================
let feedbackState = {
    satisfaction_globale: 0,
    facilite_utilisation: 0,
    utilite: 0,
    currentMessageId: null,
    messagesSentCount: 0
};

const FEEDBACK_TRIGGER_COUNT = 5; // Déclencher après 5 messages

// Configuration des images de satisfaction
const SATISFACTION_IMAGES = {
    1: '/static/images/feedback-very-bad.png',    // Très insatisfait
    2: '/static/images/feedback-bad.png',         // Insatisfait
    3: '/static/images/feedback-neutral.png',     // Neutre
    4: '/static/images/feedback-good.png',        // Satisfait
    5: '/static/images/feedback-very-good.png'    // Très satisfait
};

const STAR_IMAGES = {
    empty: '/static/images/star-empty.png',
    filled: '/static/images/star-filled.png'
};

// ============================================
// AFFICHER LE WIDGET DE FEEDBACK SESSION
// ============================================

function showFeedbackModal() {
    console.log('📊 Affichage du modal de feedback...');
    
    const oldModal = document.getElementById('feedbackModal');
    if (oldModal) {
        oldModal.remove();
    }
    
    const modal = createFeedbackModal();
    document.body.appendChild(modal);
    
    setTimeout(() => {
        modal.classList.add('active');
        console.log('✅ Modal affiché');
    }, 10);
}

function createFeedbackModal() {
    const modal = document.createElement('div');
    modal.className = 'feedback-modal';
    modal.id = 'feedbackModal';
    
    modal.innerHTML = `
        <div class="feedback-content">
            <div class="feedback-header">
                <h2 class="feedback-title">Votre avis compte !</h2>
                <p class="feedback-subtitle">Aidez-nous à améliorer votre expérience</p>
            </div>

            <form class="feedback-form" id="feedbackForm">
                <!-- Satisfaction globale avec images -->
                <div class="rating-section">
                    <label class="rating-label">
                        Êtes-vous satisfait de notre service ?
                    </label>
                    <div class="image-rating" id="satisfactionRating">
                        ${createImageButtons()}
                    </div>
                </div>

                <!-- Facilité d'utilisation -->
                <div class="rating-section">
                    <label class="rating-label">
                        Le chatbot est-il facile à utiliser ?
                    </label>
                    <div class="star-rating" id="faciliteRating">
                        ${createStarRating('facilite')}
                    </div>
                </div>

                <!-- Utilité -->
                <div class="rating-section">
                    <label class="rating-label">
                        Les réponses vous ont-elles été utiles ?
                    </label>
                    <div class="star-rating" id="utiliteRating">
                        ${createStarRating('utilite')}
                    </div>
                </div>

                <!-- Commentaire -->
                <div class="form-group">
                    <label class="form-label" for="feedbackCommentaire">
                        Commentaire (optionnel)
                    </label>
                    <textarea 
                        class="form-textarea" 
                        id="feedbackCommentaire" 
                        placeholder="Partagez votre expérience..."
                        rows="3"
                    ></textarea>
                </div>

                <!-- Suggestions -->
                <div class="form-group">
                    <label class="form-label" for="feedbackSuggestions">
                        Suggestions d'amélioration (optionnel)
                    </label>
                    <textarea 
                        class="form-textarea" 
                        id="feedbackSuggestions" 
                        placeholder="Comment pouvons-nous faire mieux ?"
                        rows="3"
                    ></textarea>
                </div>

                <!-- Actions -->
                <div class="feedback-actions">
                    <button type="button" class="btn btn-secondary" onclick="window.feedbackSystem.close()">
                        Annuler
                    </button>
                    <button type="submit" class="btn btn-primary">
                        Envoyer mon avis
                    </button>
                </div>
            </form>
        </div>
    `;
    
    setTimeout(() => {
        const form = modal.querySelector('#feedbackForm');
        if (form) {
            form.addEventListener('submit', submitFeedback);
        }
        initFeedbackRatings(modal);
    }, 50);
    
    modal.addEventListener('click', (e) => {
        if (e.target === modal) {
            closeFeedbackModal();
        }
    });
    
    return modal;
}

function createImageButtons() {
    const labels = [
        'Très insatisfait',
        'Insatisfait',
        'Neutre',
        'Satisfait',
        'Très satisfait'
    ];
    
    return [1, 2, 3, 4, 5].map(value => `
        <button type="button" class="image-btn" data-value="${value}" data-type="satisfaction">
            <img src="${SATISFACTION_IMAGES[value]}" alt="${labels[value - 1]}" class="rating-image">
            <span class="rating-label-text">${labels[value - 1]}</span>
        </button>
    `).join('');
}

function createStarRating(type) {
    return Array(5).fill(0).map((_, i) => `
        <button type="button" class="star-btn" data-value="${i + 1}" data-type="${type}">
            <img src="${STAR_IMAGES.empty}" alt="Star" class="star-image" data-index="${i}">
        </button>
    `).join('');
}

function initFeedbackRatings(modal) {
    // Image buttons
    modal.querySelectorAll('.image-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            const value = parseInt(this.dataset.value);
            feedbackState.satisfaction_globale = value;
            
            modal.querySelectorAll('.image-btn').forEach(b => {
                b.classList.remove('active');
            });
            this.classList.add('active');
            console.log('👍 Satisfaction sélectionnée:', value);
        });
    });
    
    // Star ratings
    ['facilite', 'utilite'].forEach(type => {
        const container = modal.querySelector(`#${type}Rating`);
        if (!container) return;
        
        const stars = container.querySelectorAll('.star-btn');
        
        stars.forEach((star) => {
            star.addEventListener('click', function() {
                const value = parseInt(this.dataset.value);
                const key = type === 'facilite' ? 
                           'facilite_utilisation' : 'utilite';
                
                feedbackState[key] = value;
                updateStarDisplay(container, value);
                console.log(`⭐ ${key} sélectionné:`, value);
            });
            
            star.addEventListener('mouseenter', function() {
                const value = parseInt(this.dataset.value);
                updateStarDisplay(container, value);
            });
        });
        
        container.addEventListener('mouseleave', function() {
            const key = type === 'facilite' ? 
                       'facilite_utilisation' : 'utilite';
            const currentValue = feedbackState[key];
            updateStarDisplay(container, currentValue);
        });
    });
}

function updateStarDisplay(container, value) {
    const stars = container.querySelectorAll('.star-image');
    stars.forEach((star, i) => {
        if (i < value) {
            star.src = STAR_IMAGES.filled;
        } else {
            star.src = STAR_IMAGES.empty;
        }
    });
}

// ============================================
// SOUMISSION DU FEEDBACK SESSION
// ============================================

async function submitFeedback(event) {
    event.preventDefault();
    
    console.log('📤 Soumission du feedback...');
    
    if (feedbackState.satisfaction_globale === 0 ||
        feedbackState.facilite_utilisation === 0 ||
        feedbackState.utilite === 0) {
        alert('⚠️ Veuillez remplir toutes les évaluations');
        return;
    }
    
    const commentaire = document.getElementById('feedbackCommentaire')?.value || null;
    const suggestions = document.getElementById('feedbackSuggestions')?.value || null;
    
    const sessionInfo = await getSessionInfo();
    if (!sessionInfo) {
        alert('⚠️ Session invalide');
        return;
    }
    
    try {
        const response = await fetch('/api/feedback/session', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                session_id: sessionInfo.session_id,
                satisfaction_globale: feedbackState.satisfaction_globale,
                facilite_utilisation: feedbackState.facilite_utilisation,
                utilite: feedbackState.utilite,
                commentaire,
                suggestions
            })
        });
        
        const data = await response.json();
        
        if (data.success) {
            console.log('✅ Feedback envoyé avec succès');
            showFeedbackSuccess();
            
            setTimeout(() => {
                closeFeedbackModal();
                resetFeedbackState();
            }, 2000);
        } else {
            console.error('❌ Erreur:', data.error);
            alert('⚠️ ' + (data.error || 'Erreur lors de l\'envoi'));
        }
    } catch (error) {
        console.error('❌ Erreur envoi feedback:', error);
        alert('⚠️ Impossible d\'envoyer votre avis');
    }
}

function showFeedbackSuccess() {
    const modal = document.getElementById('feedbackModal');
    if (!modal) return;
    
    const content = modal.querySelector('.feedback-content');
    if (!content) return;
    
    content.innerHTML = `
        <div class="success-message">
            <img src="/static/images/success-icon.png" alt="Succès" class="success-icon-img">
            <h3 class="success-title">Merci pour votre retour !</h3>
            <p class="success-text">
                Votre avis nous aide à améliorer continuellement notre service.
            </p>
        </div>
    `;
}

function closeFeedbackModal() {
    const modal = document.getElementById('feedbackModal');
    if (modal) {
        modal.classList.remove('active');
        setTimeout(() => {
            modal.remove();
        }, 300);
    }
}

function resetFeedbackState() {
    feedbackState = {
        satisfaction_globale: 0,
        facilite_utilisation: 0,
        utilite: 0,
        currentMessageId: null,
        messagesSentCount: 0
    };
}

// ============================================
// FEEDBACK RAPIDE PAR MESSAGE (THUMBS UP/DOWN)
// ============================================

function addQuickFeedbackButtons(messageElement, messageId) {
    if (messageElement.querySelector('.quick-feedback-buttons')) {
        return;
    }
    
    const feedbackDiv = document.createElement('div');
    feedbackDiv.className = 'quick-feedback-buttons';
    feedbackDiv.innerHTML = `
        <button class="quick-feedback-btn thumbs-up" 
                onclick="window.feedbackSystem.sendQuick(${messageId}, 5, 5)" 
                title="Réponse utile">
            <img src="/static/images/thumbs-up.png" alt="Utile" class="thumb-icon">
        </button>
        <button class="quick-feedback-btn thumbs-down" 
                onclick="window.feedbackSystem.sendQuick(${messageId}, 2, 2)" 
                title="Réponse non utile">
            <img src="/static/images/thumbs-down.png" alt="Non utile" class="thumb-icon">
        </button>
    `;
    
    const messageContent = messageElement.querySelector('.message-content');
    if (messageContent) {
        messageContent.appendChild(feedbackDiv);
        console.log('👍👎 Boutons ajoutés au message', messageId);
    }
}

async function sendQuickFeedback(messageId, pertinence, satisfaction) {
    try {
        console.log('📤 Envoi feedback rapide:', { messageId, pertinence, satisfaction });
        
        const sessionInfo = await getSessionInfo();
        if (!sessionInfo) {
            console.error('Session introuvable');
            return;
        }
        
        const response = await fetch('/api/feedback/message', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                session_id: sessionInfo.session_id,
                message_id: messageId,
                pertinence,
                satisfaction,
                commentaire: null
            })
        });
        
        const data = await response.json();
        
        if (data.success) {
            console.log('✅ Feedback rapide envoyé');
            
            const buttons = document.querySelectorAll(
                `[onclick*="sendQuick(${messageId}"]`
            );
            buttons.forEach(btn => {
                btn.style.opacity = '0.5';
                btn.disabled = true;
            });
        }
    } catch (error) {
        console.error('Erreur envoi feedback rapide:', error);
    }
}

// ============================================
// RÉCUPÉRATION INFO SESSION
// ============================================

async function getSessionInfo() {
    try {
        const sessionToken = window.chatbot?.sessionToken();
        if (!sessionToken) {
            console.error('❌ Pas de session token');
            return null;
        }
        
        const response = await fetch(`/api/chat/session/info?token=${sessionToken}`);
        const data = await response.json();
        
        if (data.success) {
            console.log('✅ Session info récupérée:', data.data.session_id);
            return data.data;
        } else {
            console.error('❌ Erreur session info:', data.error);
            return null;
        }
    } catch (error) {
        console.error('❌ Erreur récupération session:', error);
        return null;
    }
}

// ============================================
// DÉCLENCHEMENT AUTOMATIQUE
// ============================================

function checkFeedbackTrigger() {
    feedbackState.messagesSentCount++;
    console.log('📊 Messages envoyés:', feedbackState.messagesSentCount);
    
    if (feedbackState.messagesSentCount === FEEDBACK_TRIGGER_COUNT) {
        setTimeout(() => {
            if (confirm('Que pensez-vous de notre chatbot jusqu\'à présent ? Souhaitez-vous partager votre avis ?')) {
                showFeedbackModal();
            }
        }, 1000);
    }
}

window.addEventListener('beforeunload', () => {
    if (feedbackState.messagesSentCount >= 3) {
        const sessionToken = window.chatbot?.sessionToken();
        if (sessionToken) {
            localStorage.setItem('feedback_pending', sessionToken);
        }
    }
});

// ============================================
// INITIALISATION
// ============================================

function initFeedbackSystem() {
    console.log('🎯 Système de feedback initialisé');
    
    const pendingFeedback = localStorage.getItem('feedback_pending');
    if (pendingFeedback) {
        setTimeout(() => {
            if (confirm('Souhaitez-vous donner votre avis sur votre dernière conversation ?')) {
                showFeedbackModal();
            }
            localStorage.removeItem('feedback_pending');
        }, 2000);
    }
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initFeedbackSystem);
} else {
    initFeedbackSystem();
}

// ============================================
// EXPORT GLOBAL
// ============================================

window.feedbackSystem = {
    show: showFeedbackModal,
    close: closeFeedbackModal,
    addQuickButtons: addQuickFeedbackButtons,
    checkTrigger: checkFeedbackTrigger,
    sendQuick: sendQuickFeedback
};

console.log('✅ Module de feedback chargé');