# routes/feedback_routes.py - COMPLET AVEC FEEDBACK SESSION
from flask import Blueprint, request, jsonify
from config.database import db_config
from utils.decorators import login_required, admin_required
from utils.logger import logger
from datetime import datetime

feedback_bp = Blueprint('feedback', __name__, url_prefix='/api/feedback')


@feedback_bp.route('/message', methods=['POST'])
def feedback_message():
    """
    Ajouter un feedback sur un message spécifique (thumbs up/down)
    
    Body:
        {
            "session_id": int,
            "message_id": int,
            "pertinence": int (1-5),
            "satisfaction": int (1-5),
            "commentaire": string (optionnel)
        }
    """
    try:
        data = request.get_json()
        
        # Valider les données requises
        required = ['session_id', 'message_id', 'pertinence', 'satisfaction']
        missing = [field for field in required if field not in data]
        
        if missing:
            return jsonify({
                'success': False,
                'error': f'Champs manquants: {", ".join(missing)}'
            }), 400
        
        # Valider les valeurs
        pertinence = data['pertinence']
        satisfaction = data['satisfaction']
        
        if not (1 <= pertinence <= 5):
            return jsonify({
                'success': False,
                'error': 'Pertinence doit être entre 1 et 5'
            }), 400
        
        if not (1 <= satisfaction <= 5):
            return jsonify({
                'success': False,
                'error': 'Satisfaction doit être entre 1 et 5'
            }), 400
        
        # Insérer dans feedback_utilisateur
        query = """
        INSERT INTO feedback_utilisateur (
            session_id, 
            message_id, 
            pertinence, 
            satisfaction, 
            commentaire
        )
        VALUES (%s, %s, %s, %s, %s)
        RETURNING feedback_id
        """
        
        result = db_config.execute_query(
            query,
            [
                data['session_id'],
                data['message_id'],
                pertinence,
                satisfaction,
                data.get('commentaire')
            ]
        )
        
        if result:
            feedback_id = result[0]['feedback_id']
            logger.info(f"Feedback message ajouté: {feedback_id}")
            
            return jsonify({
                'success': True,
                'feedback_id': feedback_id,
                'message': 'Merci pour votre retour !'
            }), 201
        else:
            return jsonify({
                'success': False,
                'error': 'Erreur lors de l\'enregistrement'
            }), 500
            
    except Exception as e:
        logger.error(f"Erreur feedback message: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': 'Erreur serveur'
        }), 500


@feedback_bp.route('/session', methods=['POST'])
def feedback_session():
    """
    Ajouter un feedback complet sur une session
    
    Body:
        {
            "session_id": int,
            "satisfaction_globale": int (1-5),
            "facilite_utilisation": int (1-5),
            "utilite": int (1-5),
            "commentaire": string (optionnel),
            "suggestions": string (optionnel)
        }
    """
    try:
        data = request.get_json()
        
        # Valider les données requises
        required = ['session_id', 'satisfaction_globale', 'facilite_utilisation', 'utilite']
        missing = [field for field in required if field not in data]
        
        if missing:
            return jsonify({
                'success': False,
                'error': f'Champs manquants: {", ".join(missing)}'
            }), 400
        
        # Valider les valeurs
        for field in ['satisfaction_globale', 'facilite_utilisation', 'utilite']:
            value = data[field]
            if not (1 <= value <= 5):
                return jsonify({
                    'success': False,
                    'error': f'{field} doit être entre 1 et 5'
                }), 400
        
        # Insérer dans feedback_session
        query = """
        INSERT INTO feedback_session (
            session_id,
            satisfaction_globale,
            facilite_utilisation,
            utilite,
            commentaire,
            suggestions
        )
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING feedback_session_id
        """
        
        result = db_config.execute_query(
            query,
            [
                data['session_id'],
                data['satisfaction_globale'],
                data['facilite_utilisation'],
                data['utilite'],
                data.get('commentaire'),
                data.get('suggestions')
            ]
        )
        
        if result:
            feedback_id = result[0]['feedback_session_id']
            logger.info(f"Feedback session ajouté: {feedback_id}")
            
            # Mettre à jour le score de satisfaction de la session
            update_query = """
            UPDATE sessions_conversation 
            SET satisfaction_score = %s 
            WHERE session_id = %s
            """
            db_config.execute_query(
                update_query,
                [data['satisfaction_globale'], data['session_id']],
                fetch=False
            )
            
            return jsonify({
                'success': True,
                'feedback_id': feedback_id,
                'message': 'Merci pour votre évaluation détaillée !'
            }), 201
        else:
            return jsonify({
                'success': False,
                'error': 'Erreur lors de l\'enregistrement'
            }), 500
            
    except Exception as e:
        logger.error(f"Erreur feedback session: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': 'Erreur serveur'
        }), 500


@feedback_bp.route('/stats', methods=['GET'])
@login_required
def get_statistics():
    """
    Obtenir les statistiques de satisfaction
    
    Query params:
        days: int (défaut: 30) - Nombre de jours à analyser
    """
    try:
        days = request.args.get('days', 30, type=int)
        
        if days < 1 or days > 365:
            return jsonify({
                'success': False,
                'error': 'Le nombre de jours doit être entre 1 et 365'
            }), 400
        
        # Stats feedback_session
        query_session = """
        SELECT 
            COUNT(fs.feedback_session_id) as total_feedbacks_session,
            ROUND(AVG(fs.satisfaction_globale), 2) as satisfaction_moyenne,
            ROUND(AVG(fs.facilite_utilisation), 2) as facilite_moyenne,
            ROUND(AVG(fs.utilite), 2) as utilite_moyenne,
            
            -- Distribution
            COUNT(CASE WHEN fs.satisfaction_globale = 1 THEN 1 END) as note_1,
            COUNT(CASE WHEN fs.satisfaction_globale = 2 THEN 1 END) as note_2,
            COUNT(CASE WHEN fs.satisfaction_globale = 3 THEN 1 END) as note_3,
            COUNT(CASE WHEN fs.satisfaction_globale = 4 THEN 1 END) as note_4,
            COUNT(CASE WHEN fs.satisfaction_globale = 5 THEN 1 END) as note_5,
            
            -- NPS
            ROUND(
                (COUNT(CASE WHEN fs.satisfaction_globale >= 4 THEN 1 END)::DECIMAL / 
                 NULLIF(COUNT(fs.feedback_session_id), 0) * 100) -
                (COUNT(CASE WHEN fs.satisfaction_globale <= 2 THEN 1 END)::DECIMAL / 
                 NULLIF(COUNT(fs.feedback_session_id), 0) * 100),
                2
            ) as nps_score
        FROM feedback_session fs
        WHERE fs.date_feedback >= CURRENT_DATE - INTERVAL '%s days'
        """
        
        result_session = db_config.execute_query(query_session, [days])
        
        # Stats feedback_utilisateur (messages)
        query_message = """
        SELECT 
            COUNT(fu.feedback_id) as total_feedbacks_message,
            ROUND(AVG(fu.pertinence), 2) as pertinence_moyenne,
            ROUND(AVG(fu.satisfaction), 2) as satisfaction_message_moyenne
        FROM feedback_utilisateur fu
        WHERE fu.created_at >= CURRENT_DATE - INTERVAL '%s days'
        """
        
        result_message = db_config.execute_query(query_message, [days])
        
        # Total sessions
        query_sessions = """
        SELECT COUNT(DISTINCT session_id) as total_sessions
        FROM sessions_conversation
        WHERE date_debut >= CURRENT_DATE - INTERVAL '%s days'
        """
        
        result_total = db_config.execute_query(query_sessions, [days])
        
        stats_session = result_session[0] if result_session else {}
        stats_message = result_message[0] if result_message else {}
        total_sessions = result_total[0]['total_sessions'] if result_total else 0
        
        # Calcul taux de réponse
        total_feedbacks = stats_session.get('total_feedbacks_session', 0)
        taux_reponse = 0
        if total_sessions > 0:
            taux_reponse = round((total_feedbacks / total_sessions) * 100, 2)
        
        return jsonify({
            'success': True,
            'periode': f'{days} derniers jours',
            'metriques': {
                'satisfaction_moyenne': float(stats_session.get('satisfaction_moyenne', 0) or 0),
                'facilite_moyenne': float(stats_session.get('facilite_moyenne', 0) or 0),
                'utilite_moyenne': float(stats_session.get('utilite_moyenne', 0) or 0),
                'pertinence_moyenne': float(stats_message.get('pertinence_moyenne', 0) or 0),
                'total_feedback_session': total_feedbacks,
                'total_feedbacks_message': stats_message.get('total_feedbacks_message', 0),
                'total_sessions': total_sessions,
                'nps_score': float(stats_session.get('nps_score', 0) or 0),
                'taux_reponse': taux_reponse
            },
            'distribution': {
                1: stats_session.get('note_1', 0),
                2: stats_session.get('note_2', 0),
                3: stats_session.get('note_3', 0),
                4: stats_session.get('note_4', 0),
                5: stats_session.get('note_5', 0)
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Erreur stats satisfaction: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': 'Erreur serveur'
        }), 500


@feedback_bp.route('/recent', methods=['GET'])
@login_required
def get_recent_feedbacks():
    """
    Obtenir les feedbacks de session les plus récents
    
    Query params:
        limit: int (défaut: 50)
    """
    try:
        limit = request.args.get('limit', 50, type=int)
        
        if limit < 1 or limit > 200:
            return jsonify({
                'success': False,
                'error': 'La limite doit être entre 1 et 200'
            }), 400
        
        query = """
        SELECT 
            fs.*,
            s.session_token,
            s.date_debut as session_date,
            c.nom,
            c.prenom,
            c.email
        FROM feedback_session fs
        JOIN sessions_conversation s ON fs.session_id = s.session_id
        LEFT JOIN clients c ON s.client_id = c.client_id
        ORDER BY fs.date_feedback DESC
        LIMIT %s
        """
        
        feedbacks = db_config.execute_query(query, [limit])
        
        return jsonify({
            'success': True,
            'data': feedbacks,
            'count': len(feedbacks)
        }), 200
        
    except Exception as e:
        logger.error(f"Erreur récupération feedbacks: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': 'Erreur serveur'
        }), 500


@feedback_bp.route('/negative', methods=['GET'])
@login_required
def get_negative_feedbacks():
    """
    Obtenir les feedbacks négatifs (satisfaction <= 2)
    """
    try:
        query = """
        SELECT 
            fs.*,
            s.session_token,
            c.email,
            c.nom,
            c.prenom
        FROM feedback_session fs
        JOIN sessions_conversation s ON fs.session_id = s.session_id
        LEFT JOIN clients c ON s.client_id = c.client_id
        WHERE fs.satisfaction_globale <= 2
        AND fs.date_feedback >= CURRENT_DATE - INTERVAL '30 days'
        ORDER BY fs.date_feedback DESC
        LIMIT 100
        """
        
        feedbacks = db_config.execute_query(query)
        
        return jsonify({
            'success': True,
            'data': feedbacks,
            'count': len(feedbacks),
            'alert': len(feedbacks) > 0
        }), 200
        
    except Exception as e:
        logger.error(f"Erreur feedbacks négatifs: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': 'Erreur serveur'
        }), 500


@feedback_bp.route('/suggestions', methods=['GET'])
@login_required
def get_suggestions():
    """
    Obtenir les suggestions d'amélioration
    """
    try:
        limit = request.args.get('limit', 100, type=int)
        
        query = """
        SELECT 
            fs.suggestions,
            fs.commentaire,
            fs.satisfaction_globale,
            fs.date_feedback,
            c.email,
            c.nom,
            c.prenom
        FROM feedback_session fs
        JOIN sessions_conversation s ON fs.session_id = s.session_id
        LEFT JOIN clients c ON s.client_id = c.client_id
        WHERE fs.suggestions IS NOT NULL 
        AND fs.suggestions != ''
        ORDER BY fs.date_feedback DESC
        LIMIT %s
        """
        
        suggestions = db_config.execute_query(query, [limit])
        
        return jsonify({
            'success': True,
            'data': suggestions,
            'count': len(suggestions)
        }), 200
        
    except Exception as e:
        logger.error(f"Erreur suggestions: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': 'Erreur serveur'
        }), 500


@feedback_bp.route('/dashboard', methods=['GET'])
@admin_required
def get_dashboard():
    """
    Dashboard de satisfaction complet pour l'admin
    """
    try:
        # Stats 7 jours
        stats_7j = get_stats_internal(7)
        
        # Stats 30 jours
        stats_30j = get_stats_internal(30)
        
        # Feedbacks négatifs récents
        query_negatifs = """
        SELECT 
            fs.satisfaction_globale,
            fs.facilite_utilisation,
            fs.utilite,
            fs.commentaire,
            fs.date_feedback,
            c.email,
            c.nom,
            c.prenom
        FROM feedback_session fs
        JOIN sessions_conversation s ON fs.session_id = s.session_id
        LEFT JOIN clients c ON s.client_id = c.client_id
        WHERE fs.satisfaction_globale <= 2
        AND fs.date_feedback >= CURRENT_DATE - INTERVAL '7 days'
        ORDER BY fs.date_feedback DESC
        LIMIT 10
        """
        
        negatifs = db_config.execute_query(query_negatifs)
        
        # Suggestions récentes
        query_suggestions = """
        SELECT 
            fs.suggestions,
            fs.satisfaction_globale,
            fs.date_feedback,
            c.email
        FROM feedback_session fs
        JOIN sessions_conversation s ON fs.session_id = s.session_id
        LEFT JOIN clients c ON s.client_id = c.client_id
        WHERE fs.suggestions IS NOT NULL
        AND fs.suggestions != ''
        ORDER BY fs.date_feedback DESC
        LIMIT 10
        """
        
        suggestions = db_config.execute_query(query_suggestions)
        
        return jsonify({
            'success': True,
            'data': {
                'stats_7j': stats_7j,
                'stats_30j': stats_30j,
                'feedbacks_negatifs': {
                    'count': len(negatifs),
                    'data': negatifs
                },
                'suggestions_recentes': {
                    'count': len(suggestions),
                    'data': suggestions
                }
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Erreur dashboard: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': 'Erreur serveur'
        }), 500


def get_stats_internal(days):
    """Fonction interne pour récupérer les stats"""
    query = """
    SELECT 
        ROUND(AVG(fs.satisfaction_globale), 2) as satisfaction_moyenne,
        ROUND(AVG(fs.facilite_utilisation), 2) as facilite_moyenne,
        ROUND(AVG(fs.utilite), 2) as utilite_moyenne,
        COUNT(fs.feedback_session_id) as total_feedbacks,
        ROUND(
            (COUNT(CASE WHEN fs.satisfaction_globale >= 4 THEN 1 END)::DECIMAL / 
             NULLIF(COUNT(fs.feedback_session_id), 0) * 100) -
            (COUNT(CASE WHEN fs.satisfaction_globale <= 2 THEN 1 END)::DECIMAL / 
             NULLIF(COUNT(fs.feedback_session_id), 0) * 100),
            2
        ) as nps_score
    FROM feedback_session fs
    WHERE fs.date_feedback >= CURRENT_DATE - INTERVAL '%s days'
    """
    
    result = db_config.execute_query(query, [days])
    
    if result:
        return {
            'satisfaction_moyenne': float(result[0]['satisfaction_moyenne'] or 0),
            'facilite_moyenne': float(result[0]['facilite_moyenne'] or 0),
            'utilite_moyenne': float(result[0]['utilite_moyenne'] or 0),
            'total_feedbacks': result[0]['total_feedbacks'],
            'nps_score': float(result[0]['nps_score'] or 0)
        }
    
    return {
        'satisfaction_moyenne': 0,
        'facilite_moyenne': 0,
        'utilite_moyenne': 0,
        'total_feedbacks': 0,
        'nps_score': 0
    }