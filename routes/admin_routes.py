# routes/admin_routes.py - VERSION FINALE COMPLÈTE CORRIGÉE
from flask import Blueprint, request, jsonify, render_template, session
from services.analytics_service import AnalyticsService
from utils.decorators import admin_required, log_request
from config.database import db_config
from utils.logger import logger
import secrets

admin_bp = Blueprint('admin', __name__)
analytics_service = AnalyticsService()

# ============================================================================
# CONSTANTES - MAPPING DES TRANSACTIONS ET COMPTES
# ============================================================================

# Mapping frontend → base de données pour TRANSACTIONS
TRANSACTION_TYPE_MAP = {
    'depot': 'credit',
    'retrait': 'debit',
    'virement': 'virement',
    'credit': 'credit',
    'debit': 'debit'
}

ALLOWED_TRANSACTION_TYPES = {'debit', 'credit', 'virement', 'retrait', 'depot'}
ALLOWED_TRANSACTION_STATUS = {'en_attente', 'effectuee', 'rejetee', 'annulee'}

# Mapping frontend → base de données pour TYPES DE COMPTE
ACCOUNT_TYPE_MAP = {
    'business': 'pro',
    'checking': 'courant',
    'savings': 'epargne',
    'pro': 'pro',
    'courant': 'courant',
    'epargne': 'epargne'
}

ALLOWED_ACCOUNT_TYPES = {'courant', 'epargne', 'pro'}

# ============================================================================
# DASHBOARD & STATISTIQUES
# ============================================================================

@admin_bp.route('/dashboard')
@admin_required
def dashboard():
    """Page du tableau de bord admin"""
    return render_template('admin_dashboard.html')

@admin_bp.route('/stats', methods=['GET'])
@admin_required
@log_request
def get_stats():
    """Statistiques globales du système"""
    try:
        stats = analytics_service.get_global_stats()
        return jsonify({
            'success': True, 
            'data': stats,
            'admin': session.get('admin_username')
        }), 200
    except Exception as e:
        logger.error(f"Erreur stats: {e}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500

# ============================================================================
# GESTION DES CLIENTS
# ============================================================================

@admin_bp.route('/clients', methods=['GET'])
@admin_required
def get_clients():
    """Liste de tous les clients avec statistiques"""
    try:
        limit = request.args.get('limit', 100, type=int)
        search = request.args.get('search', '').strip()
        
        base_query = """
        SELECT 
            c.client_id,
            c.nom,
            c.prenom,
            c.email,
            c.telephone,
            c.date_creation,
            c.derniere_connexion,
            c.is_active,
            COUNT(DISTINCT cb.compte_id) as nb_comptes,
            COUNT(DISTINCT s.session_id) as nb_sessions,
            COUNT(DISTINCT m.message_id) as nb_messages,
            COALESCE(SUM(cb.solde), 0) as solde_total
        FROM clients c
        LEFT JOIN comptes_bancaires cb ON c.client_id = cb.client_id
        LEFT JOIN sessions_conversation s ON c.client_id = s.client_id
        LEFT JOIN messages m ON s.session_id = m.session_id
        WHERE c.is_active = true
        """
        
        params = []
        if search:
            base_query += """
            AND (
                LOWER(c.nom) LIKE LOWER(%s) OR 
                LOWER(c.prenom) LIKE LOWER(%s) OR 
                LOWER(c.email) LIKE LOWER(%s)
            )
            """
            pattern = f'%{search}%'
            params = [pattern, pattern, pattern]
        
        base_query += """
        GROUP BY c.client_id
        ORDER BY c.date_creation DESC
        LIMIT %s
        """
        params.append(limit)
        
        clients = db_config.execute_query(base_query, params)
        
        return jsonify({
            'success': True,
            'data': clients,
            'count': len(clients)
        }), 200
        
    except Exception as e:
        logger.error(f"Erreur get_clients: {e}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500

@admin_bp.route('/clients/<int:client_id>', methods=['GET'])
@admin_required
def get_client_detail(client_id):
    """Détails complets d'un client"""
    try:
        client_query = """
        SELECT 
            client_id, nom, prenom, email, telephone, date_naissance,
            date_creation, derniere_connexion, is_active
        FROM clients
        WHERE client_id = %s
        """
        client = db_config.execute_query(client_query, [client_id])
        
        if not client:
            return jsonify({'success': False, 'error': 'Client introuvable'}), 404
        
        comptes_query = """
        SELECT compte_id, numero_compte, type_compte, solde, devise, statut, date_creation
        FROM comptes_bancaires
        WHERE client_id = %s
        ORDER BY date_creation DESC
        """
        comptes = db_config.execute_query(comptes_query, [client_id])
        
        transactions_query = """
        SELECT 
            t.transaction_id, t.type_transaction, t.montant, cb.devise,
            t.description, t.date_transaction, t.statut, cb.numero_compte
        FROM transactions t
        JOIN comptes_bancaires cb ON t.compte_id = cb.compte_id
        WHERE cb.client_id = %s
        ORDER BY t.date_transaction DESC
        LIMIT 20
        """
        transactions = db_config.execute_query(transactions_query, [client_id])
        
        sessions_query = """
        SELECT 
            s.session_id, s.date_debut, s.date_fin, s.statut,
            COUNT(m.message_id) as nb_messages
        FROM sessions_conversation s
        LEFT JOIN messages m ON s.session_id = m.session_id
        WHERE s.client_id = %s
        GROUP BY s.session_id, s.date_debut, s.date_fin, s.statut
        ORDER BY s.date_debut DESC
        LIMIT 10
        """
        sessions = db_config.execute_query(sessions_query, [client_id])
        
        return jsonify({
            'success': True,
            'data': {
                'client': client[0],
                'comptes': comptes,
                'transactions': transactions,
                'sessions': sessions
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Erreur get_client_detail: {e}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500

@admin_bp.route('/clients/<int:client_id>/toggle-active', methods=['POST'])
@admin_required
def toggle_client_active(client_id):
    """Activer/Désactiver un client"""
    try:
        query = """
        UPDATE clients 
        SET is_active = NOT is_active
        WHERE client_id = %s
        RETURNING client_id, is_active
        """
        
        result = db_config.execute_query(query, [client_id])
        
        if result:
            logger.info(f"Client {client_id} {'activé' if result[0]['is_active'] else 'désactivé'} par {session.get('admin_username')}")
            return jsonify({'success': True, 'data': result[0]}), 200
        
        return jsonify({'success': False, 'error': 'Client introuvable'}), 404
        
    except Exception as e:
        logger.error(f"Erreur toggle_client_active: {e}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500

# ============================================================================
# GESTION DES COMPTES BANCAIRES
# ============================================================================

@admin_bp.route('/comptes', methods=['GET'])
@admin_required
def get_all_comptes():
    """Liste de tous les comptes bancaires"""
    try:
        limit = request.args.get('limit', 100, type=int)
        statut = request.args.get('statut', None)
        
        query = """
        SELECT 
            cb.compte_id, cb.numero_compte, cb.type_compte, cb.solde, cb.devise,
            cb.statut, cb.date_creation, c.client_id, c.nom, c.prenom, c.email
        FROM comptes_bancaires cb
        JOIN clients c ON cb.client_id = c.client_id
        WHERE 
            CASE WHEN %s IS NOT NULL THEN cb.statut = %s ELSE TRUE END
        ORDER BY cb.date_creation DESC
        LIMIT %s
        """
        
        comptes = db_config.execute_query(query, [statut, statut, limit])
        
        return jsonify({
            'success': True,
            'data': comptes,
            'count': len(comptes)
        }), 200
        
    except Exception as e:
        logger.error(f"Erreur get_all_comptes: {e}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500

@admin_bp.route('/clients/<int:client_id>/comptes', methods=['POST'])
@admin_required
def create_compte_for_client(client_id):
    """Créer un nouveau compte pour un client"""
    try:
        data = request.get_json()
        
        type_compte_input = data.get('type_compte', 'courant')
        devise = data.get('devise', 'XOF')
        solde_initial = data.get('solde_initial', 0)
        
        type_compte = ACCOUNT_TYPE_MAP.get(type_compte_input.lower(), type_compte_input.lower())
        
        if type_compte not in ALLOWED_ACCOUNT_TYPES:
            return jsonify({
                'success': False, 
                'error': f'Type de compte invalide: {type_compte_input}'
            }), 400
        
        check_query = "SELECT client_id FROM clients WHERE client_id = %s"
        client = db_config.execute_query(check_query, [client_id])
        
        if not client:
            return jsonify({'success': False, 'error': 'Client introuvable'}), 404
        
        numero_compte = f"BF{secrets.token_hex(8).upper()}"
        
        insert_query = """
        INSERT INTO comptes_bancaires 
        (client_id, numero_compte, type_compte, solde, devise, statut)
        VALUES (%s, %s, %s, %s, %s, 'actif')
        RETURNING compte_id, numero_compte, type_compte, solde, devise
        """
        
        result = db_config.execute_query(
            insert_query, 
            [client_id, numero_compte, type_compte, solde_initial, devise]
        )
        
        if result:
            logger.info(f"Compte {numero_compte} créé pour client {client_id} par {session.get('admin_username')}")
            return jsonify({
                'success': True,
                'message': 'Compte créé avec succès',
                'data': result[0]
            }), 201
        
        return jsonify({'success': False, 'error': 'Échec de création'}), 500
        
    except Exception as e:
        logger.error(f"Erreur create_compte: {e}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500

# ============================================================================
# GESTION DES TRANSACTIONS
# ============================================================================

@admin_bp.route('/transactions', methods=['GET'])
@admin_required
def get_all_transactions():
    """Liste de toutes les transactions"""
    try:
        limit = request.args.get('limit', 100, type=int)
        type_transaction = request.args.get('type', None)
        
        query = """
        SELECT 
            t.transaction_id, t.type_transaction, t.montant, cb.devise,
            t.description, t.date_transaction, t.statut,
            cb.numero_compte, c.nom, c.prenom, c.email
        FROM transactions t
        JOIN comptes_bancaires cb ON t.compte_id = cb.compte_id
        JOIN clients c ON cb.client_id = c.client_id
        WHERE 
            CASE WHEN %s IS NOT NULL THEN t.type_transaction = %s ELSE TRUE END
        ORDER BY t.date_transaction DESC
        LIMIT %s
        """
        
        transactions = db_config.execute_query(query, [type_transaction, type_transaction, limit])
        
        return jsonify({
            'success': True,
            'data': transactions,
            'count': len(transactions)
        }), 200
        
    except Exception as e:
        logger.error(f"Erreur get_all_transactions: {e}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500

@admin_bp.route('/transactions', methods=['POST'])
@admin_required
def create_transaction():
    """Créer une transaction admin"""
    try:
        data = request.get_json()
        
        required = ['compte_id', 'type_transaction', 'montant', 'description']
        if not all(k in data for k in required):
            return jsonify({'success': False, 'error': 'Données incomplètes'}), 400
        
        conn = db_config.pool.getconn()
        cursor = conn.cursor()
        
        try:
            type_trans_input = data['type_transaction'].lower()
            type_trans = TRANSACTION_TYPE_MAP.get(type_trans_input, type_trans_input)
            
            if type_trans not in ALLOWED_TRANSACTION_TYPES:
                return jsonify({'success': False, 'error': f'Type invalide: {type_trans_input}'}), 400
            
            insert_query = """
            INSERT INTO transactions 
            (compte_id, type_transaction, montant, description, statut)
            VALUES (%s, %s, %s, %s, 'effectuee')
            RETURNING transaction_id, date_transaction
            """
            
            cursor.execute(insert_query, [
                data['compte_id'],
                type_trans,
                abs(data['montant']),
                data['description']
            ])
            
            transaction = cursor.fetchone()
            
            if type_trans in ('credit', 'depot'):
                cursor.execute("UPDATE comptes_bancaires SET solde = solde + %s WHERE compte_id = %s", 
                             [abs(data['montant']), data['compte_id']])
            else:
                cursor.execute("UPDATE comptes_bancaires SET solde = solde - %s WHERE compte_id = %s", 
                             [abs(data['montant']), data['compte_id']])
            
            conn.commit()
            
            logger.info(f"Transaction {transaction[0]} créée par {session.get('admin_username')}")
            
            return jsonify({
                'success': True,
                'message': 'Transaction créée avec succès',
                'data': {'transaction_id': transaction[0], 'date_transaction': transaction[1]}
            }), 201
            
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()
            db_config.pool.putconn(conn)
        
    except Exception as e:
        logger.error(f"Erreur create_transaction: {e}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500

# ============================================================================
# ✅ ESCALADES & SUPPORT (CORRIGÉ)
# ============================================================================

@admin_bp.route('/escalations', methods=['GET'])
@admin_required
def get_escalations():
    """Liste des escalades en attente"""
    try:
        query = """
        SELECT 
            e.escalation_id, e.session_id, e.motif, e.priorite, e.statut,
            e.date_escalade, e.date_resolution,
            c.nom, c.prenom, c.email, c.telephone
        FROM escalations e
        JOIN sessions_conversation s ON e.session_id = s.session_id
        JOIN clients c ON s.client_id = c.client_id
        WHERE e.statut IN ('en_attente', 'en_cours')
        ORDER BY 
            CASE e.priorite 
                WHEN 'haute' THEN 1 
                WHEN 'moyenne' THEN 2 
                ELSE 3 
            END,
            e.date_escalade DESC
        """
        
        escalations = db_config.execute_query(query)
        
        return jsonify({
            'success': True,
            'data': escalations,
            'count': len(escalations)
        }), 200
        
    except Exception as e:
        logger.error(f"Erreur get_escalations: {e}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500

@admin_bp.route('/escalations/<int:escalation_id>/assign', methods=['POST'])
@admin_required
def assign_escalation(escalation_id):
    """
    ✅ CORRIGÉ : Prendre en charge une escalade ET envoyer un message au client
    🔧 FIX : Utiliser source='admin' ET expediteur='admin' pour que le client reçoive le message
    """
    try:
        data = request.get_json()
        notes = data.get('notes', 'Un conseiller prend en charge votre demande.')
        
        # 1. Récupérer la session_id de l'escalade
        query_session = """
        SELECT e.session_id, c.prenom
        FROM escalations e
        JOIN sessions_conversation s ON e.session_id = s.session_id
        LEFT JOIN clients c ON s.client_id = c.client_id
        WHERE e.escalation_id = %s
        """
        session_result = db_config.execute_query(query_session, [escalation_id])
        
        if not session_result:
            return jsonify({'success': False, 'error': 'Escalation introuvable'}), 404
        
        session_id = session_result[0]['session_id']
        client_prenom = session_result[0].get('prenom', 'Client')
        
        # 2. Insérer un message dans la conversation du client
        message_admin = f"""Bonjour {client_prenom},

Un conseiller a pris en charge votre demande.

📝 Note du conseiller : {notes}

Nous vous contacterons rapidement pour vous assister."""
        
        # 🔧 CORRECTION CRITIQUE 1 : Utiliser source='admin' (pas 'bot')
        # 🔧 CORRECTION CRITIQUE 2 : Utiliser expediteur='admin' (pas 'bot')
        # 🔧 CORRECTION CRITIQUE 3 : Ajouter un contenu clair et distinct
        insert_message_query = """
        INSERT INTO messages (session_id, expediteur, source, contenu, date_message)
        VALUES (%s, 'admin', 'admin', %s, NOW())
        RETURNING message_id, date_message
        """
        message_result = db_config.execute_query(
            insert_message_query, 
            [session_id, message_admin]
        )
        
        if not message_result:
            logger.error(f"❌ Échec insertion message pour session {session_id}")
            return jsonify({
                'success': False, 
                'error': 'Erreur lors de l\'envoi du message'
            }), 500
        
        message_id = message_result[0]['message_id']
        logger.info(f"✅ Message {message_id} inséré dans session {session_id} avec source='admin'")
        
        # 3. Mettre à jour l'escalade
        update_query = """
        UPDATE escalations 
        SET 
            statut = 'en_cours',
            admin_id = (SELECT user_id FROM admin_users WHERE username = %s),
            notes_admin = %s
        WHERE escalation_id = %s
        RETURNING escalation_id, statut
        """
        
        result = db_config.execute_query(
            update_query, 
            [session.get('admin_username'), notes, escalation_id]
        )
        
        if result:
            logger.info(f"✅ Escalation {escalation_id} assignée + message {message_id} envoyé dans session {session_id}")
            return jsonify({
                'success': True,
                'data': result[0],
                'message_sent': True,
                'message_id': message_id
            }), 200
        
        return jsonify({'success': False, 'error': 'Erreur assignation'}), 500
        
    except Exception as e:
        logger.error(f"❌ Erreur assign_escalation: {e}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500
    
# ============================================================================
# ✅ FRAUDE (CORRIGÉ - SANS type_alerte)
# ============================================================================

@admin_bp.route('/fraud', methods=['GET'])
@admin_required
def get_fraud_alerts():
    """
    Liste des alertes fraude - VERSION CORRIGÉE
    Retire la colonne type_alerte qui n'existe pas dans le schéma
    """
    try:
        query = """
        SELECT 
            af.alerte_id, 
            af.date_alerte, 
            af.score_fraude,
            af.statut, 
            af.commentaire,
            t.transaction_id,
            t.montant,
            t.type_transaction,
            t.date_transaction,
            t.description,
            c.numero_compte,
            cl.client_id,
            cl.nom,
            cl.prenom,
            cl.email
        FROM alertes_fraude af
        JOIN transactions t ON af.transaction_id = t.transaction_id
        JOIN comptes_bancaires c ON t.compte_id = c.compte_id
        JOIN clients cl ON c.client_id = cl.client_id
        WHERE af.statut IN ('nouvelle', 'en_cours')
        ORDER BY 
            CASE 
                WHEN af.score_fraude >= 0.90 THEN 1
                WHEN af.score_fraude >= 0.75 THEN 2
                ELSE 3
            END,
            af.date_alerte DESC
        LIMIT 50
        """
        
        alerts = db_config.execute_query(query)
        
        # Formater les résultats avec niveau de risque calculé
        formatted_alerts = []
        for alert in alerts:
            score = float(alert['score_fraude']) if alert['score_fraude'] else 0.0
            
            # Calculer le niveau de risque basé sur le score
            if score >= 0.90:
                niveau_risque = 'critique'
            elif score >= 0.75:
                niveau_risque = 'eleve'
            elif score >= 0.60:
                niveau_risque = 'moyen'
            else:
                niveau_risque = 'faible'
            
            formatted_alerts.append({
                'alerte_id': alert['alerte_id'],
                'date_alerte': alert['date_alerte'].isoformat() if alert['date_alerte'] else None,
                'score_fraude': score,
                'niveau_risque': niveau_risque,  # Calculé dynamiquement
                'statut': alert['statut'],
                'commentaire': alert['commentaire'],
                'transaction': {
                    'transaction_id': alert['transaction_id'],
                    'montant': float(alert['montant']) if alert['montant'] else 0.0,
                    'type_transaction': alert['type_transaction'],
                    'date_transaction': alert['date_transaction'].isoformat() if alert['date_transaction'] else None,
                    'description': alert['description']
                },
                'client': {
                    'client_id': alert['client_id'],
                    'nom': alert['nom'],
                    'prenom': alert['prenom'],
                    'email': alert['email'],
                    'numero_compte': alert['numero_compte']
                }
            })
        
        return jsonify({
            'success': True,
            'data': formatted_alerts,
            'count': len(formatted_alerts)
        }), 200
        
    except Exception as e:
        logger.error(f"❌ Erreur get_fraud_alerts: {e}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500

@admin_bp.route('/fraud/<int:alerte_id>/resolve', methods=['POST'])
@admin_required
def resolve_fraud(alerte_id):
    """Résoudre une alerte fraude"""
    try:
        data = request.get_json()
        resolution = data.get('resolution', 'legitimate')
        commentaire = data.get('commentaire', '')
        
        # Déterminer le nouveau statut basé sur la résolution
        if resolution == 'legitimate':
            statut = 'faux_positif'
        elif resolution == 'fraud':
            statut = 'validée'
        else:
            statut = 'rejetée'
        
        query = """
        UPDATE alertes_fraude
        SET 
            statut = %s,
            commentaire = CASE 
                WHEN %s != '' THEN %s 
                ELSE commentaire 
            END
        WHERE alerte_id = %s
        RETURNING alerte_id, statut, score_fraude
        """
        
        result = db_config.execute_query(
            query, 
            [statut, commentaire, commentaire, alerte_id]
        )
        
        if result:
            logger.info(f"Alerte fraude {alerte_id} résolue ({resolution}) par {session.get('admin_username')}")
            return jsonify({
                'success': True, 
                'data': result[0],
                'message': f'Alerte marquée comme {statut}'
            }), 200
        
        return jsonify({'success': False, 'error': 'Alerte introuvable'}), 404
        
    except Exception as e:
        logger.error(f"Erreur resolve_fraud: {e}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500

# ============================================================================
# SESSIONS & CONVERSATIONS
# ============================================================================

@admin_bp.route('/sessions', methods=['GET'])
@admin_required
def get_all_sessions():
    """Liste des sessions avec détails"""
    try:
        limit = request.args.get('limit', 50, type=int)
        
        query = """
        SELECT 
            s.session_id, s.session_token, s.client_id,
            c.nom, c.prenom, c.email,
            s.date_debut, s.date_fin, s.statut,
            COUNT(m.message_id) as nb_messages,
            AVG(CASE WHEN f.feedback_id IS NOT NULL THEN f.satisfaction ELSE NULL END) as satisfaction_moyenne
        FROM sessions_conversation s
        LEFT JOIN clients c ON s.client_id = c.client_id
        LEFT JOIN messages m ON s.session_id = m.session_id
        LEFT JOIN feedback_utilisateur f ON s.session_id = f.session_id
        GROUP BY s.session_id, c.client_id
        ORDER BY s.date_debut DESC
        LIMIT %s
        """
        
        sessions = db_config.execute_query(query, [limit])
        
        return jsonify({
            'success': True,
            'data': sessions,
            'count': len(sessions)
        }), 200
        
    except Exception as e:
        logger.error(f"Erreur get_all_sessions: {e}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500

# ============================================================================
# ENTRAÎNEMENT & SYSTÈME
# ============================================================================

@admin_bp.route('/train', methods=['POST'])
@admin_required
@log_request
def train_model():
    """Réentraîner le modèle NLP"""
    try:
        from nlp.nlp_engine import NLPEngine
        nlp = NLPEngine()
        nlp.entrainer()
        
        logger.info(f"Modèle réentraîné par {session.get('admin_username')}")
        
        return jsonify({
            'success': True, 
            'message': 'Modèle réentraîné avec succès',
            'trained_by': session.get('admin_username')
        }), 200
        
    except Exception as e:
        logger.error(f"Erreur train_model: {e}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500

@admin_bp.route('/system/health', methods=['GET'])
@admin_required
def system_health():
    """État de santé du système"""
    try:
        health = {
            'database': 'healthy',
            'nlp_engine': 'healthy',
            'sessions_actives': 0
        }
        
        try:
            result = db_config.execute_query("SELECT 1")
            health['database'] = 'healthy' if result else 'unhealthy'
        except:
            health['database'] = 'unhealthy'
        
        try:
            sessions_query = "SELECT COUNT(*) as count FROM sessions_conversation WHERE statut = 'ouverte'"
            result = db_config.execute_query(sessions_query)
            health['sessions_actives'] = result[0]['count'] if result else 0
        except:
            pass
        
        return jsonify({
            'success': True,
            'data': health
        }), 200
        
    except Exception as e:
        logger.error(f"Erreur system_health: {e}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500
    
# ============================================================================
# 💬 CHAT ADMIN - INTERFACE DE CONVERSATION EN TEMPS RÉEL
# ============================================================================

@admin_bp.route('/chat/<int:session_id>')
@admin_required
def admin_chat_interface(session_id):
    """
    Interface de chat pour converser avec un client en temps réel
    """
    try:
        # Récupérer les infos de la session et du client
        query = """
        SELECT 
            s.session_id,
            s.session_token,
            s.statut,
            s.date_debut,
            c.client_id,
            c.nom,
            c.prenom,
            c.email,
            c.telephone,
            e.escalation_id,
            e.motif,
            e.priorite,
            e.date_escalade
        FROM sessions_conversation s
        JOIN clients c ON s.client_id = c.client_id
        LEFT JOIN escalations e ON s.session_id = e.session_id
        WHERE s.session_id = %s
        """
        
        result = db_config.execute_query(query, [session_id])
        
        if not result:
            return "Session introuvable", 404
        
        session_data = result[0]
        
        # Récupérer les comptes du client
        comptes_query = """
        SELECT 
            compte_id,
            numero_compte,
            type_compte,
            solde,
            devise,
            statut
        FROM comptes_bancaires
        WHERE client_id = %s
        """
        comptes = db_config.execute_query(comptes_query, [session_data['client_id']])
        
        return render_template('admin_chat.html', 
                             session=session_data,
                             comptes=comptes)
        
    except Exception as e:
        logger.error(f"❌ Erreur admin_chat_interface: {e}", exc_info=True)
        return f"Erreur: {str(e)}", 500


@admin_bp.route('/sessions/<int:session_id>/messages', methods=['GET'])
@admin_required
def get_session_messages(session_id):
    """
    📨 Récupérer tous les messages d'une session (pour l'admin)
    """
    try:
        query = """
        SELECT 
            message_id,
            contenu as message_texte,
            expediteur as source,
            intention_detectee,
            confiance_score,
            date_message
        FROM messages
        WHERE session_id = %s
        ORDER BY date_message ASC
        """
        
        messages = db_config.execute_query(query, [session_id])
        
        return jsonify({
            'success': True,
            'data': messages or [],
            'count': len(messages) if messages else 0
        }), 200
        
    except Exception as e:
        logger.error(f"❌ Erreur get_session_messages: {e}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500


@admin_bp.route('/messages/new', methods=['POST'])
@admin_required
def admin_get_new_messages():
    """
    📬 Polling des nouveaux messages pour l'admin
    Récupère uniquement les messages USER (envoyés par le client)
    """
    try:
        data = request.get_json()
        session_id = data.get('session_id')
        after_message_id = data.get('after_message_id', 0)
        
        if not session_id:
            return jsonify({
                'success': False,
                'error': 'session_id requis'
            }), 400
        
        # Récupérer uniquement les messages USER plus récents
        query = """
        SELECT 
            message_id,
            contenu as message_texte,
            expediteur as source,
            date_message
        FROM messages
        WHERE session_id = %s
        AND message_id > %s
        AND expediteur = 'user'
        ORDER BY message_id ASC
        """
        
        messages = db_config.execute_query(
            query,
            [session_id, after_message_id]
        )
        
        if messages and len(messages) > 0:
            logger.info(f"📬 {len(messages)} nouveau(x) message(s) client pour session {session_id}")
        
        return jsonify({
            'success': True,
            'messages': messages or [],
            'count': len(messages) if messages else 0
        }), 200
        
    except Exception as e:
        logger.error(f"❌ Erreur admin_get_new_messages: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'error': 'Erreur serveur'
        }), 500


@admin_bp.route('/send-message', methods=['POST'])
@admin_required
def admin_send_message():
    """
    ✉️ Envoyer un message du conseiller au client
    """
    try:
        data = request.get_json()
        session_id = data.get('session_id')
        message = data.get('message')
        
        if not session_id or not message:
            return jsonify({
                'success': False,
                'error': 'session_id et message requis'
            }), 400
        
        # Insérer le message avec source='admin'
        insert_query = """
        INSERT INTO messages (session_id, expediteur, source, contenu, date_message)
        VALUES (%s, 'admin', 'admin', %s, NOW())
        RETURNING message_id, date_message
        """
        
        result = db_config.execute_query(
            insert_query,
            [session_id, message]
        )
        
        if not result:
            return jsonify({
                'success': False,
                'error': 'Échec envoi message'
            }), 500
        
        message_id = result[0]['message_id']
        date_message = result[0]['date_message']
        
        logger.info(f"✅ Message {message_id} envoyé par admin dans session {session_id}")
        
        return jsonify({
            'success': True,
            'data': {
                'message_id': message_id,
                'date_message': date_message.isoformat() if date_message else None
            }
        }), 200
        
    except Exception as e:
        logger.error(f"❌ Erreur admin_send_message: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@admin_bp.route('/escalations/<int:escalation_id>/resolve', methods=['POST'])
@admin_required
def resolve_escalation(escalation_id):
    """
    ✅ Marquer une escalade comme résolue
    """
    try:
        data = request.get_json()
        resolution_notes = data.get('notes', '')
        
        # Mettre à jour l'escalade
        query = """
        UPDATE escalations
        SET 
            statut = 'résolue',
            date_resolution = NOW(),
            notes_admin = CASE 
                WHEN notes_admin IS NULL THEN %s
                ELSE notes_admin || E'\n\n--- RÉSOLUTION ---\n' || %s
            END
        WHERE escalation_id = %s
        RETURNING escalation_id, session_id
        """
        
        result = db_config.execute_query(
            query,
            [resolution_notes, resolution_notes, escalation_id]
        )
        
        if result:
            session_id = result[0]['session_id']
            
            # Envoyer un message au client
            message_client = f"""✅ Votre demande a été résolue avec succès.

{resolution_notes if resolution_notes else 'Notre équipe a traité votre demande.'}

N'hésitez pas à nous contacter si vous avez d'autres questions."""
            
            insert_msg = """
            INSERT INTO messages (session_id, expediteur, source, contenu, date_message)
            VALUES (%s, 'admin', 'admin', %s, NOW())
            """
            db_config.execute_query(insert_msg, [session_id, message_client], fetch=False)
            
            logger.info(f"✅ Escalation {escalation_id} résolue par {session.get('admin_username')}")
            
            return jsonify({
                'success': True,
                'message': 'Escalade marquée comme résolue'
            }), 200
        
        return jsonify({
            'success': False,
            'error': 'Escalation introuvable'
        }), 404
        
    except Exception as e:
        logger.error(f"❌ Erreur resolve_escalation: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@admin_bp.route('/client/<int:client_id>/history', methods=['GET'])
@admin_required
def get_client_chat_history(client_id):
    """
    📜 Historique complet des conversations d'un client
    """
    try:
        query = """
        SELECT 
            s.session_id,
            s.date_debut,
            s.date_fin,
            s.statut,
            COUNT(m.message_id) as nb_messages,
            MAX(m.date_message) as dernier_message
        FROM sessions_conversation s
        LEFT JOIN messages m ON s.session_id = m.session_id
        WHERE s.client_id = %s
        GROUP BY s.session_id
        ORDER BY s.date_debut DESC
        LIMIT 20
        """
        
        history = db_config.execute_query(query, [client_id])
        
        return jsonify({
            'success': True,
            'data': history or []
        }), 200
        
    except Exception as e:
        logger.error(f"❌ Erreur get_client_chat_history: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500