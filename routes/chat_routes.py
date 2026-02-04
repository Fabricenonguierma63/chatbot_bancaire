# routes/chat_routes.py - VERSION FINALE CORRIGÉE
from flask import Blueprint, request, jsonify, session
from services.chat_service import ChatService
from utils.decorators import login_required
from utils.logger import logger
from config.database import db_config

chat_bp = Blueprint('chat', __name__)
chat_service = ChatService()

@chat_bp.route('/session/create', methods=['POST'])
@login_required
def create_session():
    """Créer une nouvelle session"""
    try:
        data = request.get_json() or {}
        client_id = data.get('client_id') or session.get('client_id') or session.get('user_id')
        
        logger.info(f"📝 Création session - client_id: {client_id}")
        
        result = chat_service.create_session(
            client_id=client_id,
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        
        return jsonify({'success': True, 'data': result}), 201
        
    except Exception as e:
        logger.error(f"❌ Erreur création session: {str(e)}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500


@chat_bp.route('/session/end', methods=['POST'])
@login_required
def end_session():
    """
    Fermer proprement une session
    """
    try:
        data = request.get_json()
        session_token = data.get('session_token')
        
        if not session_token:
            return jsonify({
                'success': False,
                'error': 'Token de session manquant'
            }), 400
        
        # Fermer la session via le repository
        chat_service.repository.fermer_session(session_token)
        
        logger.info(f"✅ Session fermée: {session_token[:8]}...")
        
        return jsonify({
            'success': True,
            'message': 'Session fermée avec succès'
        }), 200
        
    except Exception as e:
        logger.error(f"❌ Erreur fermeture session: {str(e)}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500


@chat_bp.route('/message', methods=['POST'])
@login_required
def send_message():
    """Envoyer un message"""
    try:
        data = request.get_json()
        session_token = data.get('session_token')
        message = data.get('message')
        
        if not session_token or not message:
            return jsonify({
                'success': False, 
                'error': 'session_token et message requis'
            }), 400
        
        client_id = data.get('client_id') or session.get('client_id') or session.get('user_id')
        
        logger.info(f"💬 Message de client_id={client_id}: {message[:50]}...")
        
        result = chat_service.process_message(
            session_token=session_token,
            message_text=message,
            client_id=client_id
        )
        
        return jsonify({'success': True, 'data': result}), 200
        
    except ValueError as e:
        logger.error(f"❌ Erreur validation: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 400
    except Exception as e:
        logger.error(f"❌ Erreur traitement: {str(e)}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500


# ============================================================================
# 🔧 CORRECTION FINALE : POLLING DES NOUVEAUX MESSAGES
# ============================================================================

@chat_bp.route('/messages/new', methods=['POST'])
def get_new_messages():
    """
    📨 Récupérer les nouveaux messages depuis un message_id donné
    Utilisé par le polling côté client
    
    🔧 CORRECTIONS:
    - Table correcte: sessions_conversation (pas sessions_chat)
    - Colonne correcte: contenu (pas message_texte)
    - Accepte sessions 'ouverte' OU 'transférée'
    - Retourne 200 même en cas d'erreur (évite spam console)
    """
    try:
        data = request.get_json()
        session_token = data.get('session_token')
        after_message_id = data.get('after_message_id', 0)
        
        if not session_token:
            logger.debug("⚠️ Polling sans session_token")
            return jsonify({
                'success': False,
                'error': 'Token de session requis',
                'messages': []
            }), 200  # 200 pour éviter spam console
        
        # 🔧 CORRECTION 1: Utiliser sessions_conversation (pas sessions_chat)
        # 🔧 CORRECTION 2: Accepter 'ouverte' OU 'transférée'
        query_session = """
            SELECT session_id, statut 
            FROM sessions_conversation 
            WHERE session_token = %s 
            AND statut IN ('ouverte', 'transférée')
            LIMIT 1
        """
        
        session_result = db_config.execute_query(query_session, [session_token])
        
        if not session_result or len(session_result) == 0:
            logger.debug(f"⚠️ Session non trouvée ou fermée: {session_token[:8]}...")
            return jsonify({
                'success': False,
                'error': 'Session invalide ou fermée',
                'messages': []
            }), 200  # 200 pour éviter spam console
        
        session_id = session_result[0]['session_id']
        session_status = session_result[0]['statut']
        
        # 🔧 CORRECTION 3: Utiliser 'contenu' (pas 'message_texte')
        query_messages = """
            SELECT 
                message_id,
                contenu,
                source,
                date_message
            FROM messages
            WHERE session_id = %s
            AND message_id > %s
            ORDER BY message_id ASC
        """
        
        messages_result = db_config.execute_query(
            query_messages,
            [session_id, after_message_id]
        )
        
        if not messages_result:
            messages_result = []
        
        # Formater les messages pour le client
        messages = []
        for msg in messages_result:
            messages.append({
                'message_id': msg['message_id'],
                'message_texte': msg['contenu'],  # 🔧 Mapper contenu -> message_texte
                'source': msg['source'],
                'date_message': msg['date_message'].isoformat() if msg['date_message'] else None
            })
        
        if len(messages) > 0:
            logger.info(f"📬 {len(messages)} nouveau(x) message(s) pour session {session_id} (statut: {session_status})")
        
        return jsonify({
            'success': True,
            'messages': messages,
            'count': len(messages)
        }), 200
        
    except Exception as e:
        logger.error(f"❌ Erreur get_new_messages: {e}")
        import traceback
        logger.debug(traceback.format_exc())
        return jsonify({
            'success': False,
            'error': 'Erreur serveur',
            'messages': []
        }), 200  # 200 pour éviter spam console


# ============================================================================
# 🔧 CORRECTION : VALIDATION SESSION ROBUSTE
# ============================================================================

@chat_bp.route('/session/info', methods=['GET'])
@login_required
def get_session_info():
    """
    Obtenir les informations d'une session et vérifier sa validité
    
    🔧 CORRECTIONS:
    - Utilise sessions_conversation (pas sessions_chat)
    - Accepte le token depuis headers OU query params
    - Vérifie que le statut est 'ouverte' OU 'transférée'
    - Retourne le last_message_id pour feedback
    """
    try:
        # 🔧 Accepter token depuis headers OU query params
        session_token = (
            request.headers.get('X-Session-Token') or 
            request.args.get('token')
        )
        
        if not session_token:
            return jsonify({
                'success': False,
                'error': 'Token de session manquant'
            }), 400
        
        # 🔧 Utiliser sessions_conversation (pas sessions_chat)
        query = """
        SELECT 
            s.session_id,
            s.session_token,
            s.client_id,
            s.date_debut,
            s.date_fin,
            s.statut,
            (
                SELECT m.message_id
                FROM messages m
                WHERE m.session_id = s.session_id
                AND m.expediteur = 'bot'
                ORDER BY m.date_message DESC
                LIMIT 1
            ) as last_message_id,
            (
                SELECT COUNT(*)
                FROM messages m
                WHERE m.session_id = s.session_id
            ) as message_count
        FROM sessions_conversation s
        WHERE s.session_token = %s
        """
        
        result = db_config.execute_query(query, [session_token])
        
        if not result:
            logger.warning(f"⚠️ Session non trouvée: {session_token[:8]}...")
            return jsonify({
                'success': False,
                'error': 'Session non trouvée'
            }), 404
        
        session_data = result[0]
        
        # 🔧 Accepter 'ouverte' OU 'transférée', refuser 'terminee' ou 'fermee'
        statuts_valides = ['ouverte', 'transférée']
        if session_data['statut'] not in statuts_valides:
            logger.warning(f"⚠️ Session invalide: {session_token[:8]}... (statut={session_data['statut']})")
            return jsonify({
                'success': False,
                'error': 'Session fermée ou expirée',
                'data': {
                    'statut': session_data['statut'],
                    'date_fin': session_data.get('date_fin')
                }
            }), 410  # 410 Gone = ressource définitivement indisponible
        
        logger.info(f"✅ Session valide: {session_data['session_id']} ({session_data['message_count']} messages)")
        
        return jsonify({
            'success': True,
            'data': {
                'session_id': session_data['session_id'],
                'session_token': session_data['session_token'],
                'client_id': session_data['client_id'],
                'date_debut': session_data['date_debut'],
                'statut': session_data['statut'],
                'last_message_id': session_data['last_message_id'],
                'message_count': session_data['message_count']
            }
        }), 200
        
    except Exception as e:
        logger.error(f"❌ Erreur récupération session info: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': 'Erreur serveur'
        }), 500


@chat_bp.route('/feedback', methods=['POST'])
@login_required
def submit_feedback():
    """Soumettre un feedback"""
    try:
        data = request.get_json()
        
        result = chat_service.add_feedback(
            session_id=data.get('session_id'),
            message_id=data.get('message_id'),
            pertinence=data.get('pertinence'),
            satisfaction=data.get('satisfaction'),
            commentaire=data.get('commentaire')
        )
        
        return jsonify({'success': True, 'data': result}), 200
        
    except Exception as e:
        logger.error(f"❌ Erreur feedback: {str(e)}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500


@chat_bp.route('/history', methods=['GET'])
@login_required
def get_history():
    """Obtenir l'historique des conversations"""
    try:
        client_id = session.get('client_id') or session.get('user_id')
        
        if not client_id:
            return jsonify({
                'success': False,
                'error': 'Client non identifié'
            }), 401
        
        query = """
        SELECT 
            s.session_id,
            s.session_token,
            s.date_debut,
            s.date_fin,
            s.statut,
            COUNT(m.message_id) as message_count,
            s.satisfaction_score
        FROM sessions_conversation s
        LEFT JOIN messages m ON s.session_id = m.session_id
        WHERE s.client_id = %s
        GROUP BY s.session_id
        ORDER BY s.date_debut DESC
        LIMIT 10
        """
        
        conversations = db_config.execute_query(query, [client_id])
        
        return jsonify({
            'success': True,
            'data': conversations or []
        }), 200
        
    except Exception as e:
        logger.error(f"❌ Erreur historique: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': 'Erreur serveur'
        }), 500