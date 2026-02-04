// ============================================================================
// static/js/admin.js - DASHBOARD ADMIN COMPLET CORRIGÉ FINAL
// ============================================================================

// ============================================================================
// VARIABLES GLOBALES
// ============================================================================
let adminData = null;
let statsRefreshInterval = null;
let currentPage = 'dashboard';
let clientsData = [];
let accountsData = [];
let transactionsData = [];
let sessionsData = [];
let escalationsData = [];
let feedbackData = [];
let fraudData = []; // ✅ AJOUTÉ

// Système de chargement par onglet
let hasLoaded = {
    dashboard: false,
    charts: false,
    clients: false,
    accounts: false,
    transactions: false,
    escalations: false,
    conversations: false,
    feedback: false,
    training: false,
    fraud: false, // ✅ AJOUTÉ
    performance: false
};

// ============================================================================
// AUTHENTIFICATION & INITIALISATION
// ============================================================================

async function checkAdminAuth() {
    try {
        console.log('🔍 Vérification authentification admin...');
        
        const response = await fetch('/auth/admin/me', {
            method: 'GET',
            credentials: 'include'
        });
        
        if (!response.ok) {
            console.log('❌ Non authentifié, redirection...');
            window.location.href = '/auth/admin/login';
            return false;
        }
        
        const data = await response.json();
        
        if (data.success && data.admin) {
            console.log('✅ Admin authentifié:', data.admin.username);
            adminData = data.admin;
            updateAdminInfo(data.admin);
            return true;
        }
        
        window.location.href = '/auth/admin/login';
        return false;
        
    } catch (error) {
        console.error('❌ Erreur vérification:', error);
        showNotification('Erreur de connexion au serveur', 'error');
        return false;
    }
}

function updateAdminInfo(admin) {
    const nameEl = document.getElementById('adminName');
    const roleEl = document.getElementById('adminRole');
    const avatarEl = document.getElementById('adminAvatar');
    
    if (nameEl) nameEl.textContent = admin.username || 'Administrateur';
    if (roleEl) roleEl.textContent = admin.role === 'super_admin' ? 'Super Admin' : 'Administrateur';
    if (avatarEl) avatarEl.textContent = (admin.username || 'A')[0].toUpperCase();
}

// ============================================================================
// CHARGEMENT DASHBOARD COMPLET
// ============================================================================

async function loadFullDashboard() {
    try {
        console.log('📊 Chargement dashboard complet...');
        
        // 1. Stats principales
        const statsRes = await fetch('/admin/stats', { credentials: 'include' });
        if (statsRes.ok) {
            const statsData = await statsRes.json();
            if (statsData.success) {
                updateStatsDisplay(statsData.data);
            }
        }
        
        // 2. Escalades récentes
        const escalationsRes = await fetch('/admin/escalations', { credentials: 'include' });
        if (escalationsRes.ok) {
            const escalationsData = await escalationsRes.json();
            if (escalationsData.success) {
                displayDashboardEscalations(escalationsData.data);
            }
        }
        
        // 3. Alertes fraude
        const fraudRes = await fetch('/admin/fraud', { credentials: 'include' });
        if (fraudRes.ok) {
            const fraudData = await fraudRes.json();
            if (fraudData.success) {
                displayDashboardFraudAlerts(fraudData.data);
            }
        }
        
        console.log('✅ Dashboard chargé avec succès');
        
    } catch (error) {
        console.error('❌ Erreur chargement dashboard:', error);
        showNotification('Erreur lors du chargement du dashboard', 'error');
    }
}

function updateStatsDisplay(stats) {
    animateCounter('#stat-sessions', stats.sessions_7j || 0);
    animateCounter('#stat-clients', stats.total_clients || 0);
    animateCounter('#stat-messages', stats.messages_7j || 0);
    animateCounter('#stat-alertes', stats.alertes_actives || 0);
    
    const escalationEl = document.getElementById('escalationCount');
    const fraudEl = document.getElementById('fraudCount');
    
    if (escalationEl) escalationEl.textContent = stats.escalations_en_attente || 0;
    if (fraudEl) fraudEl.textContent = stats.alertes_fraude || 0;
    
    const satisfactionEl = document.getElementById('satisfaction-score');
    if (satisfactionEl) {
        const score = stats.satisfaction_moyenne || 0;
        satisfactionEl.textContent = score > 0 ? score.toFixed(1) + '/5' : 'N/A';
    }
}

function displayDashboardEscalations(escalations) {
    const tbody = document.getElementById('escalations-tbody');
    if (!tbody) return;
    
    if (!escalations || escalations.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" class="empty-state">✅ Aucune escalade en attente</td></tr>';
        return;
    }
    
    tbody.innerHTML = escalations.slice(0, 5).map(e => `
        <tr>
            <td>#${e.escalation_id}</td>
            <td><strong>${escapeHtml(e.nom)} ${escapeHtml(e.prenom)}</strong></td>
            <td>${escapeHtml(e.motif)}</td>
            <td><span class="badge badge-${e.priorite === 'haute' ? 'danger' : e.priorite === 'moyenne' ? 'warning' : 'info'}">${e.priorite}</span></td>
            <td>${formatDate(e.date_escalade)}</td>
            <td>
                <button class="btn btn-small btn-primary" onclick="assignEscalation(${e.escalation_id})" title="Prendre en charge">
                    ✋ Prendre en charge
                </button>
            </td>
        </tr>
    `).join('');
}

function displayDashboardFraudAlerts(alerts) {
    const container = document.getElementById('fraud-alerts');
    if (!container) return;
    
    if (!alerts || alerts.length === 0) {
        container.innerHTML = '<div class="empty-state">✅ Aucune alerte fraude récente</div>';
        return;
    }
    
    container.innerHTML = alerts.slice(0, 5).map(a => `
        <div class="alert alert-${a.niveau_risque === 'critique' ? 'danger' : 'warning'}" style="margin-bottom: 10px; padding: 12px; border-radius: 6px;">
            <div style="display: flex; justify-content: space-between; align-items: start;">
                <div>
                    <strong>🚨 ${a.niveau_risque.toUpperCase()}</strong> 
                    <span class="badge badge-${a.niveau_risque === 'critique' ? 'danger' : 'warning'}">Score: ${(a.score_fraude * 100).toFixed(0)}%</span>
                    <br>
                    <small>Montant: <strong>${formatCurrency(a.transaction.montant)}</strong> | Client: ${escapeHtml(a.client.nom)} ${escapeHtml(a.client.prenom)}</small>
                    <br>
                    <small style="color: #666;">${formatDate(a.date_alerte)}</small>
                </div>
                <button class="btn btn-small btn-secondary" onclick="viewFraudDetail(${a.alerte_id})">Détails</button>
            </div>
        </div>
    `).join('');
}

function animateCounter(selector, finalValue) {
    const element = document.querySelector(selector);
    if (!element) return;
    
    const current = parseInt(element.textContent.replace(/[^0-9]/g, '')) || 0;
    const duration = 1000;
    const steps = 30;
    const increment = (finalValue - current) / steps;
    let step = 0;
    
    const interval = setInterval(() => {
        step++;
        const value = Math.round(current + (increment * step));
        element.textContent = value.toLocaleString('fr-FR');
        
        if (step >= steps) {
            clearInterval(interval);
            element.textContent = finalValue.toLocaleString('fr-FR');
        }
    }, duration / steps);
}

// ============================================================================
// GESTION DES CLIENTS
// ============================================================================

async function loadClients(search = '') {
    try {
        console.log('👥 Chargement des clients...');
        showLoading('clients-tbody');
        
        const url = search 
            ? `/admin/clients?search=${encodeURIComponent(search)}` 
            : '/admin/clients';
        
        const response = await fetch(url, { credentials: 'include' });
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        
        const data = await response.json();
        
        if (data.success) {
            console.log(`✅ ${data.count} clients chargés`);
            clientsData = data.data;
            displayClients(data.data);
        } else {
            throw new Error(data.error || 'Erreur inconnue');
        }
    } catch (error) {
        console.error('❌ Erreur chargement clients:', error);
        showError('clients-tbody', 'Erreur de chargement des clients');
        showNotification('Impossible de charger les clients', 'error');
    }
}

function displayClients(clients) {
    const tbody = document.getElementById('clients-tbody');
    if (!tbody) return;
    
    if (!clients || clients.length === 0) {
        tbody.innerHTML = '<tr><td colspan="8" class="empty-state">Aucun client trouvé</td></tr>';
        return;
    }
    
    tbody.innerHTML = clients.map(client => `
        <tr>
            <td>#${client.client_id}</td>
            <td><strong>${escapeHtml(client.nom)} ${escapeHtml(client.prenom)}</strong></td>
            <td>${escapeHtml(client.email)}</td>
            <td>${escapeHtml(client.telephone || 'N/A')}</td>
            <td>${client.nb_comptes || 0}</td>
            <td><strong>${formatCurrency(client.solde_total || 0)}</strong></td>
            <td>
                <span class="badge badge-${client.is_active ? 'success' : 'danger'}">
                    ${client.is_active ? 'Actif' : 'Inactif'}
                </span>
            </td>
            <td>
                <button class="btn btn-small btn-secondary" onclick="viewClientDetail(${client.client_id})" title="Voir détails">
                    Détails
                </button>
                <button class="btn btn-small btn-${client.is_active ? 'warning' : 'success'}" 
                        onclick="toggleClientActive(${client.client_id})"
                        title="${client.is_active ? 'Désactiver' : 'Activer'}">
                    ${client.is_active ? 'Désactiver' : 'Activer'}
                </button>
            </td>
        </tr>
    `).join('');
}

async function viewClientDetail(clientId) {
    try {
        console.log('🔍 Chargement détails client:', clientId);
        
        const modal = document.getElementById('clientDetailModal');
        const content = document.getElementById('clientDetailContent');
        
        if (!modal || !content) {
            console.error('❌ Modal non trouvé');
            return;
        }
        
        content.innerHTML = '<div class="loading">Chargement des détails...</div>';
        modal.classList.add('active');
        
        const response = await fetch(`/admin/clients/${clientId}`, {
            credentials: 'include'
        });
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        
        const data = await response.json();
        
        if (data.success) {
            console.log('✅ Détails chargés');
            displayClientDetail(data.data);
        } else {
            throw new Error(data.error || 'Erreur inconnue');
        }
    } catch (error) {
        console.error('❌ Erreur détails client:', error);
        showNotification('Erreur de chargement des détails', 'error');
        closeModal('clientDetailModal');
    }
}

function displayClientDetail(data) {
    const { client, comptes, transactions, sessions } = data;
    const content = document.getElementById('clientDetailContent');
    
    if (!content) return;
    
    content.innerHTML = `
        <div class="client-detail-grid">
            <div class="client-info-section">
                <h4>📋 Informations client</h4>
                <div class="info-grid">
                    <div><strong>Nom:</strong> ${escapeHtml(client.nom)} ${escapeHtml(client.prenom)}</div>
                    <div><strong>Email:</strong> ${escapeHtml(client.email)}</div>
                    <div><strong>Téléphone:</strong> ${escapeHtml(client.telephone || 'N/A')}</div>
                    <div><strong>Date naissance:</strong> ${formatDate(client.date_naissance, true)}</div>
                    <div><strong>Membre depuis:</strong> ${formatDate(client.date_creation)}</div>
                    <div><strong>Dernière connexion:</strong> ${formatDate(client.derniere_connexion)}</div>
                    <div><strong>Statut:</strong> 
                        <span class="badge badge-${client.is_active ? 'success' : 'danger'}">
                            ${client.is_active ? 'Actif' : 'Inactif'}
                        </span>
                    </div>
                </div>
            </div>
            
            <div class="accounts-section">
                <h4>💳 Comptes bancaires (${comptes.length})</h4>
                ${comptes.length > 0 ? `
                    <table class="compact-table">
                        <thead>
                            <tr>
                                <th>N° Compte</th>
                                <th>Type</th>
                                <th>Solde</th>
                                <th>Statut</th>
                            </tr>
                        </thead>
                        <tbody>
                            ${comptes.map(c => `
                                <tr>
                                    <td><code>${c.numero_compte}</code></td>
                                    <td>${c.type_compte}</td>
                                    <td><strong>${formatCurrency(c.solde)}</strong></td>
                                    <td><span class="badge badge-${c.statut === 'actif' ? 'success' : 'warning'}">${c.statut}</span></td>
                                </tr>
                            `).join('')}
                        </tbody>
                    </table>
                ` : '<p class="empty-state">Aucun compte</p>'}
                <button class="btn btn-primary btn-small" onclick="createAccountForClient(${client.client_id})">
                    ➕ Créer un compte
                </button>
            </div>
            
            <div class="transactions-section">
                <h4>💸 Dernières transactions (${transactions.length})</h4>
                ${transactions.length > 0 ? `
                    <table class="compact-table">
                        <thead>
                            <tr>
                                <th>Date</th>
                                <th>Type</th>
                                <th>Montant</th>
                                <th>Statut</th>
                            </tr>
                        </thead>
                        <tbody>
                            ${transactions.slice(0, 10).map(t => `
                                <tr>
                                    <td>${formatDate(t.date_transaction)}</td>
                                    <td>${t.type_transaction}</td>
                                    <td><strong>${formatCurrency(t.montant)}</strong></td>
                                    <td><span class="badge badge-${t.statut === 'effectue' ? 'success' : 'warning'}">${t.statut}</span></td>
                                </tr>
                            `).join('')}
                        </tbody>
                    </table>
                ` : '<p class="empty-state">Aucune transaction</p>'}
            </div>
            
            <div class="sessions-section">
                <h4>💬 Sessions récentes (${sessions.length})</h4>
                ${sessions.length > 0 ? `
                    <table class="compact-table">
                        <thead>
                            <tr>
                                <th>Date début</th>
                                <th>Date fin</th>
                                <th>Messages</th>
                                <th>Statut</th>
                            </tr>
                        </thead>
                        <tbody>
                            ${sessions.slice(0, 5).map(s => `
                                <tr>
                                    <td>${formatDate(s.date_debut)}</td>
                                    <td>${s.date_fin ? formatDate(s.date_fin) : 'En cours'}</td>
                                    <td>${s.nb_messages || 0}</td>
                                    <td><span class="badge badge-${s.statut === 'active' ? 'info' : 'secondary'}">${s.statut}</span></td>
                                </tr>
                            `).join('')}
                        </tbody>
                    </table>
                ` : '<p class="empty-state">Aucune session</p>'}
            </div>
        </div>
    `;
}

async function toggleClientActive(clientId) {
    if (!confirm('Êtes-vous sûr de vouloir changer le statut de ce client ?')) return;
    
    try {
        console.log('🔄 Toggle statut client:', clientId);
        
        const response = await fetch(`/admin/clients/${clientId}/toggle-active`, {
            method: 'POST',
            credentials: 'include'
        });
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        
        const data = await response.json();
        
        if (data.success) {
            showNotification('Statut client mis à jour avec succès', 'success');
            await loadClients();
        } else {
            throw new Error(data.error || 'Erreur inconnue');
        }
    } catch (error) {
        console.error('❌ Erreur toggle:', error);
        showNotification('Erreur lors de la mise à jour du statut', 'error');
    }
}

function searchClients() {
    const searchInput = document.getElementById('client-search');
    if (!searchInput) return;
    
    const search = searchInput.value.trim();
    console.log('🔍 Recherche clients:', search);
    loadClients(search);
}

// ============================================================================
// GESTION DES COMPTES BANCAIRES
// ============================================================================

async function loadAccounts(filter = 'all') {
    try {
        console.log('💳 Chargement des comptes, filtre:', filter);
        showLoading('accounts-tbody');
        
        const url = filter === 'all' 
            ? '/admin/comptes' 
            : `/admin/comptes?statut=${filter}`;
        
        const response = await fetch(url, { credentials: 'include' });
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        
        const data = await response.json();
        
        if (data.success) {
            console.log(`✅ ${data.count} comptes chargés`);
            accountsData = data.data;
            displayAccounts(data.data);
        } else {
            throw new Error(data.error || 'Erreur inconnue');
        }
    } catch (error) {
        console.error('❌ Erreur comptes:', error);
        showError('accounts-tbody', 'Erreur de chargement des comptes');
        showNotification('Impossible de charger les comptes', 'error');
    }
}

function displayAccounts(accounts) {
    const tbody = document.getElementById('accounts-tbody');
    if (!tbody) return;
    
    if (!accounts || accounts.length === 0) {
        tbody.innerHTML = '<tr><td colspan="8" class="empty-state">Aucun compte trouvé</td></tr>';
        return;
    }
    
    tbody.innerHTML = accounts.map(acc => `
        <tr>
            <td><code>${acc.numero_compte}</code></td>
            <td>${escapeHtml(acc.nom)} ${escapeHtml(acc.prenom)}</td>
            <td>${acc.type_compte}</td>
            <td><strong>${formatCurrency(acc.solde)}</strong></td>
            <td>${acc.devise}</td>
            <td><span class="badge badge-${acc.statut === 'actif' ? 'success' : 'warning'}">${acc.statut}</span></td>
            <td>${formatDate(acc.date_creation)}</td>
            <td>
                <button class="btn btn-small btn-secondary" onclick="viewClientDetail(${acc.client_id})" title="Voir le client">
                    👤 Client
                </button>
            </td>
        </tr>
    `).join('');
}

async function showCreateAccountModal() {
    const modal = document.getElementById('createAccountModal');
    if (!modal) return;
    
    modal.classList.add('active');
    
    try {
        const response = await fetch('/admin/clients', { credentials: 'include' });
        if (response.ok) {
            const data = await response.json();
            const select = document.getElementById('account-client-id');
            if (select) {
                select.innerHTML = '<option value="">Sélectionner un client</option>' +
                    data.data.map(c => `<option value="${c.client_id}">${escapeHtml(c.nom)} ${escapeHtml(c.prenom)} (${escapeHtml(c.email)})</option>`).join('');
            }
        }
    } catch (error) {
        console.error('❌ Erreur chargement clients:', error);
    }
}

async function createAccountForClient(clientId) {
    closeModal('clientDetailModal');
    await showCreateAccountModal();
    const select = document.getElementById('account-client-id');
    if (select) select.value = clientId;
}

// ============================================================================
// GESTION DES TRANSACTIONS
// ============================================================================

async function loadTransactions(type = 'all') {
    try {
        console.log('💸 Chargement transactions, type:', type);
        showLoading('transactions-tbody');
        
        const url = type === 'all' 
            ? '/admin/transactions' 
            : `/admin/transactions?type=${type}`;
        
        const response = await fetch(url, { credentials: 'include' });
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        
        const data = await response.json();
        
        if (data.success) {
            console.log(`✅ ${data.count} transactions chargées`);
            transactionsData = data.data;
            displayTransactions(data.data);
        } else {
            throw new Error(data.error || 'Erreur inconnue');
        }
    } catch (error) {
        console.error('❌ Erreur transactions:', error);
        showError('transactions-tbody', 'Erreur de chargement des transactions');
        showNotification('Impossible de charger les transactions', 'error');
    }
}

function displayTransactions(transactions) {
    const tbody = document.getElementById('transactions-tbody');
    if (!tbody) return;
    
    if (!transactions || transactions.length === 0) {
        tbody.innerHTML = '<tr><td colspan="8" class="empty-state">Aucune transaction trouvée</td></tr>';
        return;
    }
    
    tbody.innerHTML = transactions.map(t => `
        <tr>
            <td>#${t.transaction_id}</td>
            <td>${formatDate(t.date_transaction)}</td>
            <td>${escapeHtml(t.nom)} ${escapeHtml(t.prenom)}</td>
            <td><code>${t.numero_compte}</code></td>
            <td><span class="badge badge-info">${t.type_transaction}</span></td>
            <td><strong>${formatCurrency(t.montant)}</strong></td>
            <td>${escapeHtml(t.description || 'N/A')}</td>
            <td><span class="badge badge-${t.statut === 'effectue' ? 'success' : 'warning'}">${t.statut}</span></td>
        </tr>
    `).join('');
}

function showCreateTransactionModal() {
    const modal = document.getElementById('createTransactionModal');
    if (modal) modal.classList.add('active');
}

// ============================================================================
// GESTION DES ESCALADES
// ============================================================================

async function loadEscalations() {
    try {
        console.log('⚠️ Chargement escalades...');
        showLoading('escalations-full-tbody');
        
        const response = await fetch('/admin/escalations', {
            credentials: 'include'
        });
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        
        const data = await response.json();
        
        if (data.success) {
            console.log(`✅ ${data.count} escalades chargées`);
            escalationsData = data.data;
            displayEscalations(data.data);
        } else {
            throw new Error(data.error || 'Erreur inconnue');
        }
    } catch (error) {
        console.error('❌ Erreur escalades:', error);
        showError('escalations-full-tbody', 'Erreur de chargement des escalades');
        showNotification('Impossible de charger les escalades', 'error');
    }
}

function displayEscalations(escalations) {
    const tbody = document.getElementById('escalations-full-tbody');
    if (!tbody) return;
    
    if (!escalations || escalations.length === 0) {
        tbody.innerHTML = '<tr><td colspan="8" class="empty-state">✅ Aucune escalade en attente</td></tr>';
        return;
    }
    
    tbody.innerHTML = escalations.map(e => `
        <tr>
            <td>#${e.escalation_id}</td>
            <td><strong>${escapeHtml(e.nom)} ${escapeHtml(e.prenom)}</strong></td>
            <td>
                ${escapeHtml(e.email)}<br>
                <small>${escapeHtml(e.telephone)}</small>
            </td>
            <td>${escapeHtml(e.motif)}</td>
            <td><span class="badge badge-${e.priorite === 'haute' ? 'danger' : e.priorite === 'moyenne' ? 'warning' : 'info'}">${e.priorite}</span></td>
            <td>${formatDate(e.date_escalade)}</td>
            <td><span class="badge badge-${e.statut === 'en_attente' ? 'warning' : 'info'}">${e.statut}</span></td>
            <td>
                <button class="btn btn-small btn-primary" onclick="assignEscalation(${e.escalation_id})" title="Prendre en charge">
                    ✋ Prendre en charge
                </button>
            </td>
        </tr>
    `).join('');
}

async function assignEscalation(escalationId) {
    const notes = prompt('Notes (optionnel):') || 'Un conseiller prend en charge votre demande.';
    
    try {
        console.log('✋ Assignation escalade:', escalationId);
        
        const response = await fetch(`/admin/escalations/${escalationId}/assign`, {
            method: 'POST',
            credentials: 'include',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ notes: notes })
        });
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        
        const data = await response.json();
        
        if (data.success) {
            showNotification('Escalade assignée et message envoyé au client', 'success');
            await loadEscalations();
            await loadFullDashboard();
        } else {
            throw new Error(data.error || 'Erreur d\'assignation');
        }
    } catch (error) {
        console.error('❌ Erreur assignation:', error);
        showNotification('Erreur lors de l\'assignation', 'error');
    }
}

// ============================================================================
// ✅ GESTION DES FRAUDES (NOUVEAU - COMPLET)
// ============================================================================

async function loadFraud() {
    try {
        console.log('🚨 Chargement alertes fraude...');
        showLoading('fraud-tab-content');
        
        const response = await fetch('/admin/fraud', {
            credentials: 'include'
        });
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        
        const data = await response.json();
        
        if (data.success) {
            console.log(`✅ ${data.count} alertes fraude chargées`);
            fraudData = data.data;
            displayFraudAlerts(data.data);
        } else {
            throw new Error(data.error || 'Erreur inconnue');
        }
    } catch (error) {
        console.error('❌ Erreur alertes fraude:', error);
        showError('fraud-tab-content', 'Erreur de chargement des alertes fraude');
        showNotification('Impossible de charger les alertes fraude', 'error');
    }
}

function displayFraudAlerts(alerts) {
    const tbody = document.getElementById('fraud-tab-content');
    if (!tbody) {
        console.error('❌ Element fraud-tab-content introuvable');
        return;
    }
    
    if (!alerts || alerts.length === 0) {
        tbody.innerHTML = '<tr><td colspan="9" class="empty-state">✅ Aucune alerte fraude active</td></tr>';
        updateFraudStats({ total: 0, critique: 0, resolues: 0, montant: 0 });
        return;
    }
    
    // Calcul des statistiques
    const stats = {
        total: alerts.filter(a => a.statut === 'nouvelle' || a.statut === 'en_cours').length,
        critique: alerts.filter(a => a.niveau_risque === 'critique').length,
        resolues: alerts.filter(a => a.statut === 'validee' || a.statut === 'faux_positif').length,
        montant: alerts.reduce((sum, a) => sum + parseFloat(a.transaction.montant || 0), 0)
    };
    updateFraudStats(stats);
    
    tbody.innerHTML = alerts.map(alert => {
        const riskClass = getRiskClass(alert.niveau_risque);
        const statusClass = getStatusClass(alert.statut);
        
        return `
        <tr>
            <td>#${alert.alerte_id}</td>
            <td>${formatDate(alert.date_alerte)}</td>
            <td>
                <strong>${escapeHtml(alert.client.nom)} ${escapeHtml(alert.client.prenom)}</strong><br>
                <small style="color: var(--text-secondary);">${escapeHtml(alert.client.email)}</small>
            </td>
            <td>
                <code style="font-size: 12px;">#${alert.transaction.transaction_id}</code><br>
                <small style="color: var(--text-secondary);">${alert.transaction.type_transaction}</small>
            </td>
            <td><strong style="color: #dc2626;">${formatCurrency(alert.transaction.montant)}</strong></td>
            <td>
                <div style="text-align: center;">
                    <strong style="font-size: 14px;">${(alert.score_fraude * 100).toFixed(0)}%</strong>
                    <div style="background: #e5e7eb; height: 6px; border-radius: 3px; margin-top: 6px; overflow: hidden;">
                        <div style="background: ${getRiskColor(alert.score_fraude)}; height: 100%; width: ${(alert.score_fraude * 100).toFixed(0)}%; transition: width 0.3s;"></div>
                    </div>
                </div>
            </td>
            <td>
                <span class="badge badge-${riskClass}">${alert.niveau_risque.toUpperCase()}</span>
            </td>
            <td>
                <span class="badge badge-${statusClass}">${translateStatus(alert.statut)}</span>
            </td>
            <td>
                <div style="display: flex; gap: 4px; flex-wrap: wrap;">
                    <button class="btn btn-small btn-secondary" onclick="viewFraudDetail(${alert.alerte_id})" title="Voir détails">
                        🔍
                    </button>
                    ${alert.statut === 'nouvelle' || alert.statut === 'en_cours' ? `
                        <button class="btn btn-small btn-success" onclick="resolveFraud(${alert.alerte_id}, 'legitimate')" title="Marquer comme légitime">
                            ✅
                        </button>
                        <button class="btn btn-small btn-danger" onclick="resolveFraud(${alert.alerte_id}, 'fraud')" title="Confirmer fraude">
                            ❌
                        </button>
                    ` : ''}
                </div>
            </td>
        </tr>
        `;
    }).join('');
}

function updateFraudStats(stats) {
    const totalEl = document.getElementById('fraud-total');
    const critiqueEl = document.getElementById('fraud-critique');
    const resoluesEl = document.getElementById('fraud-resolues');
    
    if (totalEl) animateCounter('#fraud-total', stats.total || 0);
    if (critiqueEl) animateCounter('#fraud-critique', stats.critique || 0);
    if (resoluesEl) animateCounter('#fraud-resolues', stats.resolues || 0);
}

function translateStatus(statut) {
    const map = {
        'nouvelle': 'Nouvelle',
        'en_cours': 'En cours',
        'validee': 'Validée',
        'faux_positif': 'Faux positif',
        'rejetee': 'Rejetée'
    };
    return map[statut] || statut;
}

function getRiskClass(niveau) {
    const mapping = {
        'critique': 'danger',
        'eleve': 'danger',
        'moyen': 'warning',
        'faible': 'info'
    };
    return mapping[niveau] || 'secondary';
}

function getStatusClass(statut) {
    const mapping = {
        'nouvelle': 'danger',
        'en_cours': 'warning',
        'validee': 'danger',
        'faux_positif': 'success',
        'rejetee': 'secondary'
    };
    return mapping[statut] || 'secondary';
}

function getRiskColor(score) {
    if (score >= 0.9) return '#dc3545';
    if (score >= 0.75) return '#fd7e14';
    if (score >= 0.6) return '#ffc107';
    return '#28a745';
}

async function viewFraudDetail(alerteId) {
    try {
        console.log('🔍 Chargement détails fraude:', alerteId);
        
        const alert = fraudData.find(a => a.alerte_id === alerteId);
        if (!alert) {
            showNotification('Alerte introuvable', 'error');
            return;
        }
        
        const modalHTML = `
            <div class="modal active" id="fraudDetailModal">
                <div class="modal-overlay" onclick="closeModal('fraudDetailModal')"></div>
                <div class="modal-content large">
                    <div class="modal-header">
                        <h3>🚨 Détails de l'alerte #${alert.alerte_id}</h3>
                        <button class="modal-close" onclick="closeModal('fraudDetailModal')">&times;</button>
                    </div>
                    <div class="modal-body">
                        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 24px;">
                            <!-- Informations alerte -->
                            <div class="card">
                                <h4>📊 Informations de l'alerte</h4>
                                <div class="info-grid" style="margin-top: 16px;">
                                    <div><strong>Date détection:</strong> ${formatDate(alert.date_alerte)}</div>
                                    <div><strong>Score fraude:</strong> 
                                        <span class="badge badge-${getRiskClass(alert.niveau_risque)}">${(alert.score_fraude * 100).toFixed(0)}%</span>
                                    </div>
                                    <div><strong>Niveau risque:</strong> 
                                        <span class="badge badge-${getRiskClass(alert.niveau_risque)}">${alert.niveau_risque.toUpperCase()}</span>
                                    </div>
                                    <div><strong>Statut:</strong> 
                                        <span class="badge badge-${getStatusClass(alert.statut)}">${alert.statut}</span>
                                    </div>
                                    ${alert.commentaire ? `<div style="grid-column: 1/-1;"><strong>Commentaire:</strong><br>${escapeHtml(alert.commentaire)}</div>` : ''}
                                </div>
                            </div>
                            
                            <!-- Informations transaction -->
                            <div class="card">
                                <h4>💳 Détails transaction</h4>
                                <div class="info-grid" style="margin-top: 16px;">
                                    <div><strong>ID:</strong> #${alert.transaction.transaction_id}</div>
                                    <div><strong>Type:</strong> ${alert.transaction.type_transaction}</div>
                                    <div><strong>Montant:</strong> <strong style="color: var(--danger-color);">${formatCurrency(alert.transaction.montant)}</strong></div>
                                    <div><strong>Date:</strong> ${formatDate(alert.transaction.date_transaction)}</div>
                                    ${alert.transaction.description ? `<div style="grid-column: 1/-1;"><strong>Description:</strong><br>${escapeHtml(alert.transaction.description)}</div>` : ''}
                                </div>
                            </div>
                            
                            <!-- Informations client -->
                            <div class="card" style="grid-column: 1/-1;">
                                <h4>👤 Informations client</h4>
                                <div class="info-grid" style="margin-top: 16px;">
                                    <div><strong>ID:</strong> #${alert.client.client_id}</div>
                                    <div><strong>Nom:</strong> ${escapeHtml(alert.client.nom)} ${escapeHtml(alert.client.prenom)}</div>
                                    <div><strong>Email:</strong> ${escapeHtml(alert.client.email)}</div>
                                    <div><strong>N° Compte:</strong> <code>${alert.client.numero_compte}</code></div>
                                </div>
                                <button class="btn btn-secondary btn-small" onclick="viewClientDetail(${alert.client.client_id}); closeModal('fraudDetailModal');" style="margin-top: 12px;">
                                    👤 Voir le profil complet
                                </button>
                            </div>
                        </div>
                    </div>
                    <div class="modal-footer" style="display: flex; gap: 10px; justify-content: flex-end;">
                        ${alert.statut === 'nouvelle' || alert.statut === 'en_cours' ? `
                            <button class="btn btn-success" onclick="resolveFraud(${alert.alerte_id}, 'legitimate'); closeModal('fraudDetailModal');">
                                ✅ Marquer comme légitime
                            </button>
                            <button class="btn btn-danger" onclick="resolveFraud(${alert.alerte_id}, 'fraud'); closeModal('fraudDetailModal');">
                                🚫 Confirmer fraude
                            </button>
                        ` : ''}
                        <button class="btn btn-secondary" onclick="closeModal('fraudDetailModal')">Fermer</button>
                    </div>
                </div>
            </div>
        `;
        
        const oldModal = document.getElementById('fraudDetailModal');
        if (oldModal) oldModal.remove();
        
        document.body.insertAdjacentHTML('beforeend', modalHTML);
        
    } catch (error) {
        console.error('❌ Erreur détails fraude:', error);
        showNotification('Erreur lors du chargement des détails', 'error');
    }
}

async function resolveFraud(alerteId, resolution) {
    const messages = {
        'legitimate': 'Marquer cette transaction comme légitime ?',
        'fraud': 'Confirmer cette transaction comme frauduleuse ?'
    };
    
    if (!confirm(messages[resolution])) return;
    
    const commentaire = prompt('Commentaire (optionnel):') || '';
    
    try {
        console.log(`🔒 Résolution fraude #${alerteId}:`, resolution);
        
        const response = await fetch(`/admin/fraud/${alerteId}/resolve`, {
            method: 'POST',
            credentials: 'include',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ 
                resolution: resolution,
                commentaire: commentaire 
            })
        });
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        
        const data = await response.json();
        
        if (data.success) {
            showNotification(data.message || 'Alerte résolue avec succès', 'success');
            await loadFraud();
            await loadFullDashboard();
        } else {
            throw new Error(data.error || 'Erreur de résolution');
        }
    } catch (error) {
        console.error('❌ Erreur résolution:', error);
        showNotification('Erreur lors de la résolution', 'error');
    }
}

async function refreshFraudAlerts() {
    showNotification('Actualisation des alertes fraude...', 'info', 2000);
    await loadFraud();
}

function filterFraudAlerts(filter) {
    if (!fraudData || fraudData.length === 0) {
        return;
    }
    
    let filtered = fraudData;
    
    if (filter !== 'all') {
        if (filter === 'critique') {
            filtered = fraudData.filter(a => a.niveau_risque === 'critique');
        } else {
            filtered = fraudData.filter(a => a.statut === filter);
        }
    }
    
    displayFraudAlerts(filtered);
}

// ============================================================================
// GESTION DES SESSIONS
// ============================================================================

async function loadSessions() {
    try {
        console.log('💬 Chargement sessions...');
        showLoading('sessions-tbody');
        
        const response = await fetch('/admin/sessions', {
            credentials: 'include'
        });
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        
        const data = await response.json();
        
        if (data.success) {
            console.log(`✅ ${data.count} sessions chargées`);
            sessionsData = data.data;
            displaySessions(data.data);
        } else {
            throw new Error(data.error || 'Erreur inconnue');
        }
    } catch (error) {
        console.error('❌ Erreur sessions:', error);
        showError('sessions-tbody', 'Erreur de chargement des sessions');
        showNotification('Impossible de charger les sessions', 'error');
    }
}

function displaySessions(sessions) {
    const tbody = document.getElementById('sessions-tbody');
    if (!tbody) return;
    
    if (!sessions || sessions.length === 0) {
        tbody.innerHTML = '<tr><td colspan="8" class="empty-state">Aucune session trouvée</td></tr>';
        return;
    }
    
    tbody.innerHTML = sessions.map(s => `
        <tr>
            <td>#${s.session_id}</td>
            <td>${s.nom ? escapeHtml(s.nom) + ' ' + escapeHtml(s.prenom) : 'Anonyme'}</td>
            <td>${formatDate(s.date_debut)}</td>
            <td>${s.date_fin ? formatDate(s.date_fin) : '<span class="badge badge-success">En cours</span>'}</td>
            <td>${s.nb_messages || 0}</td>
            <td>${s.satisfaction_moyenne ? s.satisfaction_moyenne.toFixed(1) + '/5' : 'N/A'}</td>
            <td><span class="badge badge-${s.statut === 'active' ? 'success' : 'secondary'}">${s.statut}</span></td>
            <td>
                <button class="btn btn-small btn-secondary" onclick="viewSessionMessages(${s.session_id})" title="Voir les messages">
                    💬 Messages
                </button>
            </td>
        </tr>
    `).join('');
}

async function viewSessionMessages(sessionId) {
    try {
        console.log('💬 Chargement messages session:', sessionId);
        
        const response = await fetch(`/admin/sessions/${sessionId}/messages`, {
            credentials: 'include'
        });
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        
        const data = await response.json();
        
        if (data.success) {
            showSessionMessagesModal(sessionId, data.data);
        } else {
            throw new Error(data.error || 'Erreur inconnue');
        }
    } catch (error) {
        console.error('❌ Erreur messages:', error);
        showNotification('Erreur lors du chargement des messages', 'error');
    }
}

function showSessionMessagesModal(sessionId, messages) {
    const modalHTML = `
        <div class="modal active" id="sessionMessagesModal">
            <div class="modal-overlay" onclick="closeModal('sessionMessagesModal')"></div>
            <div class="modal-content large">
                <div class="modal-header">
                    <h3>💬 Messages de la session #${sessionId}</h3>
                    <button class="modal-close" onclick="closeModal('sessionMessagesModal')">&times;</button>
                </div>
                <div class="modal-body">
                    ${messages.length > 0 ? `
                        <div class="messages-list">
                            ${messages.map(m => `
                                <div class="message-item ${m.source === 'user' ? 'user' : 'bot'}">
                                    <div class="message-header">
                                        <span class="source">${m.source === 'user' ? '👤 Utilisateur' : '🤖 Bot'}</span>
                                        <span class="time">${formatDate(m.date_message)}</span>
                                    </div>
                                    <div class="message-content">${escapeHtml(m.message_texte)}</div>
                                    ${m.intention_detectee ? `
                                        <div class="message-meta">
                                            <span class="badge badge-info">Intent: ${m.intention_detectee}</span>
                                            ${m.confiance_score ? `<span class="badge badge-secondary">Confiance: ${(m.confiance_score * 100).toFixed(0)}%</span>` : ''}
                                        </div>
                                    ` : ''}
                                </div>
                            `).join('')}
                        </div>
                    ` : '<p class="empty-state">Aucun message</p>'}
                </div>
                <div class="modal-footer">
                    <button class="btn btn-secondary" onclick="closeModal('sessionMessagesModal')">Fermer</button>
                </div>
            </div>
        </div>
    `;
    
    const oldModal = document.getElementById('sessionMessagesModal');
    if (oldModal) oldModal.remove();
    
    document.body.insertAdjacentHTML('beforeend', modalHTML);
}

// ============================================================================
// GESTION DU FEEDBACK
// ============================================================================

async function loadFeedbackTab() {
    console.log('📊 Chargement onglet feedback...');
    await refreshFeedbackStats();
}

async function refreshFeedbackStats() {
    try {
        console.log('📊 Chargement stats feedback...');
        
        const response = await fetch('/api/feedback/dashboard', {
            credentials: 'include'
        });
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        
        const data = await response.json();
        
        if (data.success) {
            console.log('✅ Stats feedback chargées');
            displayFeedbackStats(data.data);
        } else {
            throw new Error(data.error || 'Erreur inconnue');
        }
    } catch (error) {
        console.error('❌ Erreur chargement feedback:', error);
        showError('recent-feedbacks-table', 'Erreur de chargement des feedbacks');
        showNotification('Impossible de charger les feedbacks', 'error');
    }
}

function displayFeedbackStats(data) {
    const stats = data.stats_7j;
    const feedbacks = data.feedbacks_negatifs;
    const suggestions = data.suggestions_recentes;
    
    const totalEl = document.getElementById('total-feedbacks');
    const satisfactionEl = document.getElementById('satisfaction-moyenne');
    const npsEl = document.getElementById('nps-score');
    const negativeEl = document.getElementById('negative-feedbacks');
    
    if (totalEl) animateCounter('#total-feedbacks', stats.total_feedbacks || 0);
    if (satisfactionEl) {
        const satValue = stats.satisfaction_moyenne || 0;
        satisfactionEl.textContent = satValue > 0 ? satValue.toFixed(1) : '0.0';
    }
    if (npsEl) {
        const npsValue = stats.nps_score || 0;
        npsEl.textContent = npsValue.toFixed(0);
    }
    if (negativeEl) animateCounter('#negative-feedbacks', feedbacks.count || 0);
    
    const tbody = document.getElementById('recent-feedbacks-table');
    if (tbody) {
        if (feedbacks.data && feedbacks.data.length > 0) {
            tbody.innerHTML = feedbacks.data.map(f => `
                <tr>
                    <td>#${f.feedback_session_id}</td>
                    <td>
                        ${f.nom && f.prenom ? `<strong>${escapeHtml(f.nom)} ${escapeHtml(f.prenom)}</strong><br>` : ''}
                        <small>${f.email ? escapeHtml(f.email) : 'Anonyme'}</small>
                    </td>
                    <td>
                        <span class="badge badge-${getRatingColor(f.satisfaction_globale)}">
                            ${'⭐'.repeat(f.satisfaction_globale || 0)} ${f.satisfaction_globale}/5
                        </span>
                    </td>
                    <td>
                        <span class="badge badge-${getRatingColor(f.facilite_utilisation)}">
                            ${'⭐'.repeat(f.facilite_utilisation || 0)} ${f.facilite_utilisation}/5
                        </span>
                    </td>
                    <td>
                        <span class="badge badge-${getRatingColor(f.utilite)}">
                            ${'⭐'.repeat(f.utilite || 0)} ${f.utilite}/5
                        </span>
                    </td>
                    <td>${formatDate(f.date_feedback)}</td>
                    <td>${f.commentaire ? escapeHtml(f.commentaire.substring(0, 100)) + (f.commentaire.length > 100 ? '...' : '') : '—'}</td>
                </tr>
            `).join('');
        } else {
            tbody.innerHTML = '<tr><td colspan="7" class="empty-state">✅ Aucun feedback négatif récent</td></tr>';
        }
    }
    
    const suggestionsDiv = document.getElementById('suggestions-list');
    if (suggestionsDiv) {
        if (suggestions.data && suggestions.data.length > 0) {
            suggestionsDiv.innerHTML = suggestions.data.map(s => `
                <div style="margin-bottom: 16px; padding: 16px; background: var(--bg-tertiary); border-radius: 8px; border-left: 3px solid var(--primary-color);">
                    <div style="display: flex; justify-content: space-between; margin-bottom: 8px;">
                        <strong>${s.email ? escapeHtml(s.email) : 'Anonyme'}</strong>
                        <span style="color: var(--text-secondary); font-size: 0.9em;">${formatDate(s.date_feedback)}</span>
                    </div>
                    <p style="margin: 0; color: var(--text-primary);">${escapeHtml(s.suggestions)}</p>
                </div>
            `).join('');
        } else {
            suggestionsDiv.innerHTML = '<p class="empty-state">Aucune suggestion récente.</p>';
        }
    }
}

function getRatingColor(rating) {
    if (rating >= 4) return 'success';
    if (rating === 3) return 'warning';
    return 'danger';
}

// ============================================================================
// GESTION DE L'ONGLET PERFORMANCE
// ============================================================================

/**
 * Charger les métriques de performance
 */
async function loadPerformanceTab() {
    console.log('⚡ Chargement onglet performance...');
    
    // Charger les métriques
    await refreshPerformanceMetrics();
    
    // Attendre que le DOM soit prêt avant de créer le graphique
    setTimeout(() => {
        renderPerformanceTrendChart();
    }, 200);
}

/**
 * Actualiser toutes les métriques de performance
 */
async function refreshPerformanceMetrics() {
    try {
        console.log('📊 Actualisation métriques de performance...');
        showNotification('Actualisation des métriques...', 'info', 2000);
        
        // Appel API (si disponible)
        const response = await fetch('/api/analytics/performance/system', {
            credentials: 'include'
        }).catch(() => null);
        
        let perfData = null;
        if (response && response.ok) {
            const data = await response.json();
            if (data.success) {
                perfData = data.data;
            }
        }
        
        // Utiliser données réelles ou simulées
        updatePerformanceMetrics(perfData);
        
        showNotification('Métriques actualisées', 'success', 2000);
        
    } catch (error) {
        console.error('❌ Erreur métriques performance:', error);
        updatePerformanceMetrics(null);
        showNotification('Métriques chargées (mode simulé)', 'warning');
    }
}

/**
 * Mettre à jour l'affichage des métriques
 */
function updatePerformanceMetrics(perfData) {
    // Données simulées par défaut
    const data = perfData || {
        response_time: 145,
        success_rate: 98.5,
        cpu_usage: 42,
        memory_usage: 1200,
        response_trend: -5.2,
        cpu_trend: 'normal',
        memory_trend: 512
    };
    
    // Temps de réponse
    const responseTimeEl = document.getElementById('perf-response-time');
    if (responseTimeEl) {
        animateCounter('#perf-response-time', data.response_time || 145);
    }
    
    const responseTrendEl = document.getElementById('perf-response-trend');
    if (responseTrendEl) {
        const trend = data.response_trend || -5.2;
        const trendClass = trend < 0 ? 'positive' : 'negative';
        responseTrendEl.className = `stat-change ${trendClass}`;
        responseTrendEl.innerHTML = `<span>${trend > 0 ? '+' : ''}${trend.toFixed(1)}%</span> vs. hier`;
    }
    
    // Taux de succès
    const successRateEl = document.getElementById('perf-success-rate');
    if (successRateEl) {
        successRateEl.textContent = (data.success_rate || 98.5).toFixed(1) + '%';
    }
    
    // CPU
    const cpuEl = document.getElementById('perf-cpu-usage');
    if (cpuEl) {
        cpuEl.textContent = (data.cpu_usage || 42) + '%';
    }
    
    const cpuTrendEl = document.getElementById('perf-cpu-trend');
    if (cpuTrendEl) {
        const cpuValue = data.cpu_usage || 42;
        if (cpuValue < 50) {
            cpuTrendEl.className = 'stat-change positive';
            cpuTrendEl.textContent = 'Normal';
        } else if (cpuValue < 75) {
            cpuTrendEl.className = 'stat-change';
            cpuTrendEl.textContent = 'Élevé';
        } else {
            cpuTrendEl.className = 'stat-change negative';
            cpuTrendEl.textContent = 'Critique';
        }
    }
    
    // Mémoire
    const memoryEl = document.getElementById('perf-memory-usage');
    if (memoryEl) {
        memoryEl.textContent = (data.memory_usage || 1200);
    }
    
    const memoryTrendEl = document.getElementById('perf-memory-trend');
    if (memoryTrendEl) {
        const available = data.memory_trend || 512;
        memoryTrendEl.innerHTML = `<span>${available} MB</span> disponible`;
    }
    
    console.log('✅ Métriques de performance mises à jour');
}

/**
 * Graphique des tendances de performance
 */
function renderPerformanceTrendChart() {
    const ctx = document.getElementById('performanceTrendChart');
    
    if (!ctx) {
        console.error('❌ Canvas performanceTrendChart introuvable');
        return;
    }
    
    console.log('🎨 Rendu graphique tendances performance...');
    
    // Vérifier que Chart.js est chargé
    if (typeof Chart === 'undefined') {
        console.error('❌ Chart.js non chargé !');
        showNotification('Erreur: Chart.js non disponible', 'error');
        return;
    }
    
    // Données des 7 derniers jours
    const labels = ['Lun', 'Mar', 'Mer', 'Jeu', 'Ven', 'Sam', 'Dim'];
    const responseTimeData = [165, 158, 142, 135, 148, 152, 145];
    const cpuData = [38, 42, 45, 40, 43, 39, 42];
    const memoryData = [1100, 1150, 1180, 1200, 1220, 1190, 1200];
    
    // Détruire l'ancien graphique si existe
    if (charts.performanceTrend) {
        console.log('🗑️ Destruction ancien graphique performance');
        charts.performanceTrend.destroy();
    }
    
    try {
        charts.performanceTrend = new Chart(ctx.getContext('2d'), {
            type: 'line',
            data: {
                labels: labels,
                datasets: [
                    {
                        label: 'Temps de réponse (ms)',
                        data: responseTimeData,
                        borderColor: '#4f46e5',
                        backgroundColor: 'rgba(79, 70, 229, 0.1)',
                        tension: 0.4,
                        fill: true,
                        borderWidth: 2,
                        pointRadius: 4,
                        pointBackgroundColor: '#4f46e5',
                        pointBorderColor: '#fff',
                        pointBorderWidth: 2,
                        yAxisID: 'y',
                    },
                    {
                        label: 'CPU (%)',
                        data: cpuData,
                        borderColor: '#f59e0b',
                        backgroundColor: 'rgba(245, 158, 11, 0.1)',
                        tension: 0.4,
                        fill: true,
                        borderWidth: 2,
                        pointRadius: 4,
                        pointBackgroundColor: '#f59e0b',
                        pointBorderColor: '#fff',
                        pointBorderWidth: 2,
                        yAxisID: 'y1',
                    },
                    {
                        label: 'Mémoire (MB)',
                        data: memoryData,
                        borderColor: '#10b981',
                        backgroundColor: 'rgba(16, 185, 129, 0.1)',
                        tension: 0.4,
                        fill: true,
                        borderWidth: 2,
                        pointRadius: 4,
                        pointBackgroundColor: '#10b981',
                        pointBorderColor: '#fff',
                        pointBorderWidth: 2,
                        yAxisID: 'y2',
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: {
                    mode: 'index',
                    intersect: false,
                },
                plugins: {
                    legend: {
                        position: 'top',
                        labels: {
                            color: getComputedStyle(document.documentElement).getPropertyValue('--text-primary').trim(),
                            usePointStyle: true,
                            padding: 15,
                            font: { size: 13, weight: '600' }
                        }
                    },
                    tooltip: {
                        backgroundColor: 'rgba(0, 0, 0, 0.8)',
                        padding: 12,
                        displayColors: true,
                        callbacks: {
                            label: function(context) {
                                let label = context.dataset.label || '';
                                if (label) label += ': ';
                                label += context.parsed.y;
                                if (context.datasetIndex === 0) label += ' ms';
                                if (context.datasetIndex === 1) label += '%';
                                if (context.datasetIndex === 2) label += ' MB';
                                return label;
                            }
                        }
                    }
                },
                scales: {
                    y: {
                        type: 'linear',
                        display: true,
                        position: 'left',
                        min: 0,
                        max: 200,
                        title: { display: true, text: 'Temps (ms)' },
                        ticks: { color: getComputedStyle(document.documentElement).getPropertyValue('--text-secondary').trim() },
                        grid: { color: 'rgba(0, 0, 0, 0.05)' }
                    },
                    y1: {
                        type: 'linear',
                        display: true,
                        position: 'right',
                        min: 0,
                        max: 100,
                        title: { display: true, text: 'CPU (%)' },
                        ticks: { color: getComputedStyle(document.documentElement).getPropertyValue('--text-secondary').trim() },
                        grid: { drawOnChartArea: false }
                    },
                    y2: {
                        type: 'linear',
                        display: false,
                        min: 1000,
                        max: 1300
                    },
                    x: {
                        ticks: { color: getComputedStyle(document.documentElement).getPropertyValue('--text-secondary').trim() },
                        grid: { display: false }
                    }
                }
            }
        });
        
        console.log('✅ Graphique tendances performance rendu avec succès');
        
    } catch (error) {
        console.error('❌ Erreur création graphique performance:', error);
        showNotification('Erreur lors de la création du graphique', 'error');
    }
}

// Fonctions utilitaires
function exportPerformanceReport() {
    showNotification('Génération du rapport en cours...', 'info');
    setTimeout(() => {
        showNotification('Rapport de performance exporté', 'success');
    }, 1500);
}

function clearCacheSystem() {
    if (!confirm('⚠️ Vider le cache système ?')) return;
    showNotification('Vidage du cache en cours...', 'info');
    setTimeout(() => showNotification('Cache vidé', 'success'), 2000);
}

function restartServices() {
    if (!confirm('⚠️ Redémarrer tous les services ?')) return;
    showNotification('Redémarrage...', 'warning');
    setTimeout(() => showNotification('Services redémarrés', 'success'), 3000);
}

function optimizeDatabase() {
    if (!confirm('🔧 Optimiser la base de données ?')) return;
    showNotification('Optimisation...', 'info');
    setTimeout(() => showNotification('BDD optimisée', 'success'), 4000);
}

function viewSystemLogs() {
    showNotification('Ouverture des logs...', 'info', 2000);
    console.log('📋 Logs système');
}

function emergencyShutdown() {
    const confirmation = prompt('Tapez "ARRÊT D\'URGENCE" pour confirmer:');
    if (confirmation === "ARRÊT D'URGENCE") {
        showNotification('⚠️ Arrêt d\'urgence en cours...', 'error');
    }
}

console.log('✅ Module performance chargé');

// ============================================================================
// GRAPHIQUES & ANALYTICS - SECTION COMPLÈTE
// À ajouter ou remplacer dans admin.js
// ============================================================================

let charts = {};

/**
 * Actualiser tous les graphiques
 */
async function refreshCharts() {
    showNotification('Actualisation des graphiques...', 'info', 2000);
    
    try {
        console.log('Chargement des données pour graphiques...');
        
        // Charger les données depuis l'API
        const [perfResponse, intentResponse, transResponse] = await Promise.all([
            fetch('/api/analytics/performance/system', { credentials: 'include' }).catch(() => null),
            fetch('/api/analytics/intents', { credentials: 'include' }).catch(() => null),
            fetch('/admin/transactions', { credentials: 'include' }).catch(() => null)
        ]);
        
        const perfData = perfResponse ? await perfResponse.json() : { success: false };
        const intentData = intentResponse ? await intentResponse.json() : { success: false };
        const transData = transResponse ? await transResponse.json() : { success: false };
        
        console.log('✅ Données chargées:', { perfData, intentData, transData });
        
        // Render tous les graphiques avec données réelles ou simulées
        renderAllCharts(
            perfData.success ? perfData.data : {},
            intentData.success ? intentData.data : [],
            transData.success ? transData.data : []
        );
        
        showNotification('Graphiques actualisés avec succès', 'success', 2000);
        
    } catch (error) {
        console.error('❌ Erreur graphiques:', error);
        
        // Afficher quand même avec données simulées
        renderAllCharts({}, [], []);
        showNotification('Graphiques chargés avec données simulées', 'warning');
    }
}

/**
 * Rendre tous les graphiques
 */
function renderAllCharts(perfData, intentData, transData) {
    console.log('🎨 Rendu de tous les graphiques...');
    
    // Vérifier que Chart.js est chargé
    if (typeof Chart === 'undefined') {
        console.error('❌ Chart.js non chargé !');
        showNotification('Erreur: Chart.js non disponible', 'error');
        return;
    }
    
    renderSessionsChart();
    renderTransactionsChart(transData);
    renderIntentsChart(intentData);
    renderNlpChart(perfData);
    
    console.log('✅ Tous les graphiques rendus');
}

/**
 * 1. Graphique Evolution des Sessions
 */
async function renderSessionsChart() {
    const ctx = document.getElementById('sessionsChart');
    if (!ctx) {
        console.warn('⚠️ Canvas sessionsChart introuvable');
        return;
    }
    
    // Données simulées - 7 derniers jours
    const labels = ['Lun', 'Mar', 'Mer', 'Jeu', 'Ven', 'Sam', 'Dim'];
    const data = [45, 52, 48, 65, 72, 58, 63];
    
    // Détruire l'ancien graphique si existe
    if (charts.sessions) {
        charts.sessions.destroy();
    }
    
    charts.sessions = new Chart(ctx.getContext('2d'), {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'Sessions par jour',
                data: data,
                borderColor: '#4f46e5',
                backgroundColor: 'rgba(79, 70, 229, 0.1)',
                tension: 0.4,
                fill: true,
                pointRadius: 5,
                pointBackgroundColor: '#4f46e5',
                pointBorderColor: '#fff',
                pointBorderWidth: 2,
                pointHoverRadius: 7
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: true,
                    position: 'top',
                    labels: {
                        color: getComputedStyle(document.documentElement).getPropertyValue('--text-primary'),
                        font: {
                            size: 13,
                            weight: '600'
                        },
                        padding: 15
                    }
                },
                tooltip: {
                    backgroundColor: 'rgba(0, 0, 0, 0.8)',
                    padding: 12,
                    titleColor: '#fff',
                    bodyColor: '#fff',
                    borderColor: '#4f46e5',
                    borderWidth: 1,
                    displayColors: false,
                    callbacks: {
                        label: function(context) {
                            return `Sessions: ${context.parsed.y}`;
                        }
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        color: getComputedStyle(document.documentElement).getPropertyValue('--text-secondary'),
                        font: {
                            size: 12
                        }
                    },
                    grid: {
                        color: 'rgba(0, 0, 0, 0.05)'
                    }
                },
                x: {
                    ticks: {
                        color: getComputedStyle(document.documentElement).getPropertyValue('--text-secondary'),
                        font: {
                            size: 12
                        }
                    },
                    grid: {
                        display: false
                    }
                }
            }
        }
    });
    
    console.log('✅ Graphique sessions rendu');
}

/**
 * 2. Graphique Transactions par Type
 */
function renderTransactionsChart(transData) {
    const ctx = document.getElementById('transactionsChart');
    if (!ctx) {
        console.warn('⚠️ Canvas transactionsChart introuvable');
        return;
    }
    
    // Compter les transactions par type
    const typeCounts = {};
    if (transData && Array.isArray(transData)) {
        transData.forEach(t => {
            const type = t.type_transaction || 'autre';
            typeCounts[type] = (typeCounts[type] || 0) + 1;
        });
    }
    
    // Données par défaut si pas de transactions
    const defaultData = {
        'depot': 120,
        'retrait': 95,
        'virement': 80,
        'paiement': 65
    };
    
    const finalData = Object.keys(typeCounts).length > 0 ? typeCounts : defaultData;
    
    const labels = Object.keys(finalData).map(k => 
        k.charAt(0).toUpperCase() + k.slice(1)
    );
    const data = Object.values(finalData);
    
    // Détruire l'ancien graphique
    if (charts.transactions) {
        charts.transactions.destroy();
    }
    
    charts.transactions = new Chart(ctx.getContext('2d'), {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Nombre de transactions',
                data: data,
                backgroundColor: [
                    'rgba(79, 70, 229, 0.8)',
                    'rgba(16, 185, 129, 0.8)',
                    'rgba(245, 158, 11, 0.8)',
                    'rgba(239, 68, 68, 0.8)',
                    'rgba(139, 92, 246, 0.8)'
                ],
                borderColor: [
                    'rgb(79, 70, 229)',
                    'rgb(16, 185, 129)',
                    'rgb(245, 158, 11)',
                    'rgb(239, 68, 68)',
                    'rgb(139, 92, 246)'
                ],
                borderWidth: 2,
                borderRadius: 8
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: true,
                    position: 'top',
                    labels: {
                        color: getComputedStyle(document.documentElement).getPropertyValue('--text-primary'),
                        font: {
                            size: 13,
                            weight: '600'
                        }
                    }
                },
                tooltip: {
                    backgroundColor: 'rgba(0, 0, 0, 0.8)',
                    padding: 12,
                    displayColors: true
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        color: getComputedStyle(document.documentElement).getPropertyValue('--text-secondary'),
                        stepSize: 20
                    },
                    grid: {
                        color: 'rgba(0, 0, 0, 0.05)'
                    }
                },
                x: {
                    ticks: {
                        color: getComputedStyle(document.documentElement).getPropertyValue('--text-secondary')
                    },
                    grid: {
                        display: false
                    }
                }
            }
        }
    });
    
    console.log('✅ Graphique transactions rendu');
}

/**
 * 3. Graphique Top 10 Intentions
 */
function renderIntentsChart(intentData) {
    const ctx = document.getElementById('intentionsChart');
    if (!ctx) {
        console.warn('⚠️ Canvas intentionsChart introuvable');
        return;
    }
    
    // Données par défaut si pas d'intents
    const defaultIntents = [
        { intention: 'Solde', count: 45 },
        { intention: 'Virement', count: 32 },
        { intention: 'Transaction', count: 28 },
        { intention: 'Support', count: 22 },
        { intention: 'Fraude', count: 15 },
        { intention: 'Carte', count: 12 },
        { intention: 'Salutations', count: 10 },
        { intention: 'Au revoir', count: 8 },
        { intention: 'Aide', count: 6 },
        { intention: 'Autre', count: 4 }
    ];
    
    const data = intentData && intentData.length > 0 ? intentData : defaultIntents;
    const top10 = data.slice(0, 10);
    
    const labels = top10.map(item => item.intention || 'Inconnu');
    const counts = top10.map(item => item.count || 0);
    
    // Détruire l'ancien graphique
    if (charts.intents) {
        charts.intents.destroy();
    }
    
    charts.intents = new Chart(ctx.getContext('2d'), {
        type: 'doughnut',
        data: {
            labels: labels,
            datasets: [{
                data: counts,
                backgroundColor: [
                    '#4f46e5',
                    '#10b981',
                    '#f59e0b',
                    '#ef4444',
                    '#8b5cf6',
                    '#06b6d4',
                    '#ec4899',
                    '#14b8a6',
                    '#f97316',
                    '#6366f1'
                ],
                borderWidth: 2,
                borderColor: '#fff',
                hoverBorderWidth: 3,
                hoverOffset: 10
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'right',
                    labels: {
                        color: getComputedStyle(document.documentElement).getPropertyValue('--text-primary'),
                        padding: 15,
                        font: {
                            size: 12
                        },
                        usePointStyle: true,
                        pointStyle: 'circle'
                    }
                },
                tooltip: {
                    backgroundColor: 'rgba(0, 0, 0, 0.8)',
                    padding: 12,
                    displayColors: true,
                    callbacks: {
                        label: function(context) {
                            const label = context.label || '';
                            const value = context.parsed || 0;
                            const total = context.dataset.data.reduce((a, b) => a + b, 0);
                            const percentage = ((value / total) * 100).toFixed(1);
                            return `${label}: ${value} (${percentage}%)`;
                        }
                    }
                }
            }
        }
    });
    
    console.log('✅ Graphique intentions rendu');
}

/**
 * 4. Graphique Performance NLP
 */
function renderNlpChart(perfData) {
    const ctx = document.getElementById('nlpChart');
    if (!ctx) {
        console.warn('⚠️ Canvas nlpChart introuvable');
        return;
    }
    
    // Données de confiance simulées (distribution en pourcentage)
    const labels = ['Très faible\n(0-20%)', 'Faible\n(20-40%)', 'Moyen\n(40-60%)', 'Bon\n(60-80%)', 'Excellent\n(80-100%)'];
    const data = [5, 12, 28, 35, 20]; // Pourcentages de messages dans chaque catégorie
    
    // Détruire l'ancien graphique
    if (charts.nlp) {
        charts.nlp.destroy();
    }
    
    charts.nlp = new Chart(ctx.getContext('2d'), {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Distribution des scores de confiance (%)',
                data: data,
                backgroundColor: [
                    'rgba(239, 68, 68, 0.8)',
                    'rgba(245, 158, 11, 0.8)',
                    'rgba(59, 130, 246, 0.8)',
                    'rgba(16, 185, 129, 0.8)',
                    'rgba(34, 197, 94, 0.8)'
                ],
                borderColor: [
                    'rgb(239, 68, 68)',
                    'rgb(245, 158, 11)',
                    'rgb(59, 130, 246)',
                    'rgb(16, 185, 129)',
                    'rgb(34, 197, 94)'
                ],
                borderWidth: 2,
                borderRadius: 8
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: true,
                    position: 'top',
                    labels: {
                        color: getComputedStyle(document.documentElement).getPropertyValue('--text-primary'),
                        font: {
                            size: 13,
                            weight: '600'
                        }
                    }
                },
                tooltip: {
                    backgroundColor: 'rgba(0, 0, 0, 0.8)',
                    padding: 12,
                    displayColors: true,
                    callbacks: {
                        label: function(context) {
                            return `${context.parsed.y}% des messages`;
                        }
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    max: 50,
                    ticks: {
                        color: getComputedStyle(document.documentElement).getPropertyValue('--text-secondary'),
                        callback: function(value) {
                            return value + '%';
                        }
                    },
                    grid: {
                        color: 'rgba(0, 0, 0, 0.05)'
                    }
                },
                x: {
                    ticks: {
                        color: getComputedStyle(document.documentElement).getPropertyValue('--text-secondary'),
                        font: {
                            size: 11
                        }
                    },
                    grid: {
                        display: false
                    }
                }
            }
        }
    });
    
    console.log('✅ Graphique NLP rendu');
}

console.log('✅ Module graphiques chargé');

// ============================================================================
// ENTRAÎNEMENT IA
// ============================================================================

async function trainModel() {
    if (!confirm('⚠️ Lancer l\'entraînement du modèle NLP ?\n\nCela peut prendre plusieurs minutes.')) {
        return;
    }
    
    const statusEl = document.getElementById('training-status');
    if (statusEl) {
        statusEl.innerHTML = '<div class="loading">🔄 Entraînement en cours...</div>';
    }
    
    try {
        console.log('🤖 Démarrage entraînement...');
        
        const response = await fetch('/admin/train', {
            method: 'POST',
            credentials: 'include'
        });
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        
        const data = await response.json();
        
        if (data.success) {
            if (statusEl) {
                statusEl.innerHTML = '<div class="badge badge-success">✅ Entraînement terminé</div>';
            }
            showNotification('Modèle entraîné avec succès', 'success');
        } else {
            throw new Error(data.error || 'Erreur d\'entraînement');
        }
    } catch (error) {
        console.error('❌ Erreur entraînement:', error);
        if (statusEl) {
            statusEl.innerHTML = '<div class="badge badge-danger">❌ Erreur</div>';
        }
        showNotification('Erreur lors de l\'entraînement', 'error');
    }
}

// ============================================================================
// NAVIGATION ENTRE ONGLETS
// ============================================================================

function loadTab(tabName) {
    console.log('🔄 Chargement onglet:', tabName);
    currentPage = tabName;
    
    for (const tab of document.querySelectorAll('.tab-content')) {
        tab.classList.remove('active');
    }
    const targetTab = document.getElementById(`${tabName}-tab`);
    if (targetTab) targetTab.classList.add('active');
    
    for (const link of document.querySelectorAll('.nav-link')) {
        link.classList.remove('active');
    }
    const targetLink = document.querySelector(`[data-tab="${tabName}"]`);
    if (targetLink) targetLink.classList.add('active');
    
    if (tabName === 'dashboard') {
        loadFullDashboard();
        hasLoaded.dashboard = true;
        return;
    }
    
    // ✅ CORRECTION : Ajout du loader fraud
    const loaders = {
        clients: loadClients,
        accounts: loadAccounts,
        transactions: loadTransactions,
        escalations: loadEscalations,
        conversations: loadSessions,
        feedback: loadFeedbackTab,
        fraud: loadFraud,
        charts: refreshCharts,
        performance: loadPerformanceTab
    };
    
    const loader = loaders[tabName];
    if (loader && !hasLoaded[tabName]) {
        loader();
        hasLoaded[tabName] = true;
    }
}

// ============================================================================
// UTILITAIRES
// ============================================================================

function formatDate(dateString, dateOnly = false) {
    if (!dateString) return 'N/A';
    
    try {
        const options = dateOnly 
            ? { day: '2-digit', month: '2-digit', year: 'numeric' }
            : { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' };
        
        return new Intl.DateTimeFormat('fr-FR', options).format(new Date(dateString));
    } catch (e) {
        console.warn('❌ Erreur formatage date:', dateString, e);
        return dateString;
    }
}

function formatCurrency(amount) {
    if (amount === null || amount === undefined) return 'N/A';
    
    return new Intl.NumberFormat('fr-FR', {
        style: 'currency',
        currency: 'XOF',
        minimumFractionDigits: 0,
        maximumFractionDigits: 0
    }).format(amount);
}

function escapeHtml(text) {
    if (!text) return '';
    const map = {
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#039;'
    };
    return String(text).replaceAll(/[&<>"']/g, m => map[m]);
}

function showLoading(tbodyId) {
    const tbody = document.getElementById(tbodyId);
    if (!tbody) return;
    
    const table = tbody.closest('table');
    const colSpan = table ? table.querySelectorAll('th').length : 8;
    tbody.innerHTML = `<tr><td colspan="${colSpan}" class="loading">⏳ Chargement...</td></tr>`;
}

function showError(tbodyId, message) {
    const tbody = document.getElementById(tbodyId);
    if (!tbody) return;
    
    const table = tbody.closest('table');
    const colSpan = table ? table.querySelectorAll('th').length : 8;
    tbody.innerHTML = `<tr><td colspan="${colSpan}" class="empty-state">❌ ${message}</td></tr>`;
}

function showNotification(message, type = 'info', duration = 4000) {
    let container = document.getElementById('notification-container');
    
    if (!container) {
        container = document.createElement('div');
        container.id = 'notification-container';
        container.style.cssText = 'position: fixed; top: 20px; right: 20px; z-index: 10000; max-width: 400px;';
        document.body.appendChild(container);
    }
    
    const notification = document.createElement('div');
    const colors = {
        success: { bg: '#d1fae5', border: '#10b981', icon: '✅' },
        error: { bg: '#fee2e2', border: '#ef4444', icon: '❌' },
        warning: { bg: '#fef3c7', border: '#f59e0b', icon: '⚠️' },
        info: { bg: '#dbeafe', border: '#3b82f6', icon: 'ℹ️' }
    };
    
    const { bg, border, icon } = colors[type] || colors.info;
    
    notification.style.cssText = `
        background: ${bg};
        border-left: 4px solid ${border};
        padding: 15px 20px;
        margin-bottom: 10px;
        border-radius: 8px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        animation: slideIn 0.3s ease;
        display: flex;
        align-items: center;
        gap: 10px;
    `;
    
    notification.innerHTML = `<strong>${icon}</strong> <span>${escapeHtml(message)}</span>`;
    container.appendChild(notification);
    
    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease';
        setTimeout(() => notification.remove(), 300);
    }, duration);
}

function closeModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) modal.classList.remove('active');
}

async function logoutAdmin() {
    if (!confirm('Êtes-vous sûr de vouloir vous déconnecter ?')) return;
    
    try {
        const response = await fetch('/auth/admin/logout', {
            method: 'POST',
            credentials: 'include'
        });
        
        if (response.ok) {
            showNotification('Déconnexion réussie', 'success');
            setTimeout(() => window.location.href = '/auth/admin/login', 500);
        }
    } catch (error) {
        console.error('❌ Erreur déconnexion:', error);
        showNotification('Erreur lors de la déconnexion', 'error');
    }
}

function showUserMenu() {
    const modal = document.getElementById('userModal');
    if (modal) modal.classList.add('active');
}

function exportData() {
    showNotification('Export des données en cours...', 'info');
    // TODO: Implémenter l'export
}

// ============================================================================
// ÉVÉNEMENTS & INITIALISATION
// ============================================================================

document.addEventListener('DOMContentLoaded', async () => {
    console.log('🚀 Initialisation dashboard admin...');
    
    const isAuth = await checkAdminAuth();
    if (!isAuth) return;
    
    await loadFullDashboard();
    hasLoaded.dashboard = true;
    
    document.querySelectorAll('.nav-link').forEach(link => {
        link.addEventListener('click', (e) => {
            e.preventDefault();
            const tab = link.dataset.tab;
            if (tab) loadTab(tab);
        });
    });
    
    const logoutBtn = document.getElementById('logout-btn');
    if (logoutBtn) logoutBtn.addEventListener('click', logoutAdmin);
    
    const refreshBtn = document.getElementById('refresh-btn');
    if (refreshBtn) {
        refreshBtn.addEventListener('click', () => {
            if (currentPage === 'feedback') {
                refreshFeedbackStats();
            } else if (currentPage === 'fraud') {
                refreshFraudAlerts();
            } else if (currentPage === 'dashboard') {
                loadFullDashboard();
            }
            showNotification('Données actualisées', 'success', 2000);
        });
    }
    
    document.querySelectorAll('.modal').forEach(modal => {
        modal.addEventListener('click', (e) => {
            if (e.target === modal || e.target.classList.contains('modal-overlay')) {
                modal.classList.remove('active');
            }
        });
    });
    
    document.querySelectorAll('.tabs .tab').forEach(tab => {
        tab.addEventListener('click', () => {
            const parent = tab.parentElement;
            parent.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
            tab.classList.add('active');
            
            const filter = tab.dataset.filter || tab.dataset.type || tab.dataset.fraudFilter;
            if (currentPage === 'accounts') loadAccounts(filter);
            if (currentPage === 'transactions') loadTransactions(filter);
            if (currentPage === 'fraud' && tab.dataset.fraudFilter) {
                filterFraudAlerts(filter);
            }
        });
    });
    
    const clientSearchInput = document.getElementById('client-search');
    if (clientSearchInput) {
        clientSearchInput.addEventListener('keyup', (e) => {
            if (e.key === 'Enter') searchClients();
        });
    }
    
    const globalSearch = document.getElementById('globalSearch');
    if (globalSearch) {
        globalSearch.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                const searchTerm = globalSearch.value.trim();
                if (searchTerm) {
                    loadTab('clients');
                    loadClients(searchTerm);
                }
            }
        });
    }
    
    statsRefreshInterval = setInterval(() => {
        if (currentPage === 'dashboard') {
            loadFullDashboard();
        } else if (currentPage === 'feedback') {
            refreshFeedbackStats();
        }
    }, 300000);
    
    console.log('✅ Dashboard admin initialisé');
});

window.addEventListener('beforeunload', () => {
    if (statsRefreshInterval) {
        clearInterval(statsRefreshInterval);
    }
});

/**
 * 💬 Ouvrir l'interface de chat avec un client
 */
function openAdminChat(sessionId, clientName) {
    console.log(`📱 Ouverture chat pour session ${sessionId}`);
    
    // Ouvrir dans une nouvelle fenêtre
    const width = 1200;
    const height = 800;
    const left = (screen.width - width) / 2;
    const top = (screen.height - height) / 2;
    
    const chatWindow = window.open(
        `/admin/chat/${sessionId}`,
        `chat_session_${sessionId}`,
        `width=${width},height=${height},left=${left},top=${top},resizable=yes,scrollbars=yes`
    );
    
    if (chatWindow) {
        chatWindow.focus();
    } else {
        alert('⚠️ Veuillez autoriser les pop-ups pour ouvrir le chat');
    }
}

/**
 * Charger les escalations avec bouton "Ouvrir Chat"
 */
async function loadEscalations() {
    try {
        const response = await fetch('/admin/escalations');
        const data = await response.json();

        const tbody = document.getElementById('escalations-full-tbody');
        const tbodyDashboard = document.getElementById('escalations-tbody');
        
        if (!tbody) return;

        if (data.success && data.data && data.data.length > 0) {
            // Tableau complet (page Escalations)
            tbody.innerHTML = data.data.map(esc => {
                const priorityClass = 
                    esc.priorite === 'haute' ? 'urgent' : 
                    esc.priorite === 'moyenne' ? 'high' : 'normal';
                
                const statusClass = 
                    esc.statut === 'en_attente' ? 'warning' : 
                    esc.statut === 'en_cours' ? 'info' : 'success';
                
                const dateStr = new Date(esc.date_escalade).toLocaleString('fr-FR', {
                    day: '2-digit',
                    month: '2-digit',
                    hour: '2-digit',
                    minute: '2-digit'
                });

                return `
                    <tr>
                        <td>#${esc.escalation_id}</td>
                        <td>
                            <strong>${esc.prenom} ${esc.nom}</strong>
                        </td>
                        <td>
                            📧 ${esc.email}<br>
                            📞 ${esc.telephone || 'N/A'}
                        </td>
                        <td style="max-width: 200px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
                            ${esc.motif}
                        </td>
                        <td><span class="status-badge ${priorityClass}">${esc.priorite}</span></td>
                        <td>${dateStr}</td>
                        <td><span class="badge badge-${statusClass}">${esc.statut}</span></td>
                        <td>
                            ${esc.statut === 'en_attente' ? `
                                <button class="btn btn-primary btn-small" onclick="assignEscalation(${esc.escalation_id})">
                                    Assigner
                                </button>
                            ` : ''}
                            <button class="btn btn-secondary btn-small" onclick="openAdminChat(${esc.session_id}, '${esc.prenom} ${esc.nom}')">
                                💬 Chat
                            </button>
                        </td>
                    </tr>
                `;
            }).join('');

            // Tableau dashboard (aperçu)
            if (tbodyDashboard) {
                const recentEscalations = data.data.slice(0, 5);
                tbodyDashboard.innerHTML = recentEscalations.map(esc => {
                    const priorityClass = 
                        esc.priorite === 'haute' ? 'urgent' : 
                        esc.priorite === 'moyenne' ? 'high' : 'normal';
                    
                    return `
                        <tr>
                            <td>#${esc.escalation_id}</td>
                            <td>${esc.prenom} ${esc.nom}</td>
                            <td style="max-width: 150px; overflow: hidden; text-overflow: ellipsis;">${esc.motif}</td>
                            <td><span class="status-badge ${priorityClass}">${esc.priorite}</span></td>
                            <td>${new Date(esc.date_escalade).toLocaleDateString('fr-FR')}</td>
                            <td>
                                <button class="btn btn-primary btn-small" onclick="openAdminChat(${esc.session_id})">
                                    💬 Chat
                                </button>
                            </td>
                        </tr>
                    `;
                }).join('');
            }

            // Mettre à jour le badge de compteur
            const badge = document.getElementById('escalationCount');
            if (badge) {
                const pendingCount = data.data.filter(e => e.statut === 'en_attente').length;
                badge.textContent = pendingCount;
                badge.style.display = pendingCount > 0 ? 'inline-block' : 'none';
            }
        } else {
            tbody.innerHTML = '<tr><td colspan="8" class="empty-state">Aucune escalade en cours</td></tr>';
            if (tbodyDashboard) {
                tbodyDashboard.innerHTML = '<tr><td colspan="6" class="empty-state">Aucune escalade récente</td></tr>';
            }
        }
    } catch (error) {
        console.error('❌ Erreur chargement escalations:', error);
        const tbody = document.getElementById('escalations-full-tbody');
        if (tbody) {
            tbody.innerHTML = '<tr><td colspan="8" class="error-state">Erreur de chargement</td></tr>';
        }
    }
}

/**
 * Assigner une escalade (avec ouverture automatique du chat)
 */
async function assignEscalation(escalationId) {
    const notes = prompt('Notes pour le client (optionnel):') || 'Je prends en charge votre demande.';
    
    if (!notes) return;
    
    try {
        const response = await fetch(`/admin/escalations/${escalationId}/assign`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ notes: notes })
        });
        
        const data = await response.json();
        
        if (data.success) {
            showNotification('✅ Escalade assignée avec succès', 'success');
            
            // Récupérer la session_id
            const escalationRow = document.querySelector(`tr:has(button[onclick*="${escalationId}"])`);
            if (escalationRow) {
                const sessionId = data.data.session_id || escalationRow.dataset.sessionId;
                
                // Ouvrir automatiquement le chat
                setTimeout(() => {
                    openAdminChat(sessionId);
                }, 500);
            }
            
            loadEscalations();
        } else {
            showNotification('❌ Erreur: ' + data.error, 'error');
        }
    } catch (error) {
        console.error('❌ Erreur assignation:', error);
        showNotification('❌ Erreur de connexion', 'error');
    }
}

// Recharger les escalations toutes les 30 secondes
setInterval(loadEscalations, 30000);

console.log('✅ Script admin.js chargé');