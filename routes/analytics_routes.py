# routes/analytics_routes.py - VERSION CORRIGÉE COMPLÈTE

from flask import Blueprint, request, jsonify
from services.analytics_service import AnalyticsService
from services.feedback_service import FeedbackService
from utils.decorators import admin_required
from utils.logger import logger
from config.database import db_config
from datetime import datetime, timedelta

analytics_bp = Blueprint('analytics', __name__)
analytics_service = AnalyticsService()
feedback_service = FeedbackService()

# ============================================================================
# ✅ CORRECTION : PERFORMANCE SYSTÈME
# ============================================================================

@analytics_bp.route('/performance/system', methods=['GET'])
@admin_required
def get_system_performance():
    """
    Métriques de performance du système en temps réel
    🔧 CORRECTION : Calcul temps de réponse basé sur messages consécutifs
    """
    try:
        logger.info("⚡ Chargement métriques de performance...")
        
        # 1. Temps de réponse moyen (entre message user et réponse bot)
        query_response_time = """
        WITH message_pairs AS (
            SELECT 
                m1.date_message as user_time,
                MIN(m2.date_message) as bot_time
            FROM messages m1
            INNER JOIN messages m2 
                ON m2.session_id = m1.session_id 
                AND m2.date_message > m1.date_message
                AND m2.expediteur = 'bot'
            WHERE m1.expediteur = 'user'
              AND m1.date_message >= NOW() - INTERVAL '24 hours'
            GROUP BY m1.message_id, m1.date_message
        )
        SELECT 
            COALESCE(
                AVG(EXTRACT(EPOCH FROM (bot_time - user_time)) * 1000),
                500
            ) as avg_response_time_ms
        FROM message_pairs
        WHERE bot_time IS NOT NULL
        """
        
        # 2. Taux de succès NLP
        query_nlp_success = """
        SELECT 
            COALESCE(
                COUNT(CASE WHEN confiance_score >= 0.7 THEN 1 END)::float / 
                NULLIF(COUNT(*), 0) * 100,
                0
            ) as nlp_success_rate
        FROM messages
        WHERE date_message >= NOW() - INTERVAL '24 hours'
          AND intention_detectee IS NOT NULL
          AND expediteur = 'user'
        """
        
        # 3. Sessions actives
        query_active_sessions = """
        SELECT COUNT(*) as active_sessions
        FROM sessions_conversation
        WHERE statut = 'ouverte'
        """
        
        # 4. Messages traités aujourd'hui
        query_messages_today = """
        SELECT COUNT(*) as messages_today
        FROM messages
        WHERE date_message >= CURRENT_DATE
        """
        
        # 5. Score NPS (depuis feedback_session)
        query_nps = """
        SELECT 
            COALESCE(
                (
                    COUNT(CASE WHEN satisfaction_globale >= 4 THEN 1 END)::float / 
                    NULLIF(COUNT(*), 0) * 100
                ) - (
                    COUNT(CASE WHEN satisfaction_globale <= 2 THEN 1 END)::float / 
                    NULLIF(COUNT(*), 0) * 100
                ),
                0
            ) as nps_score
        FROM feedback_session
        WHERE date_feedback >= NOW() - INTERVAL '7 days'
        """
        
        # Exécuter toutes les requêtes
        response_time = db_config.execute_query(query_response_time)
        nlp_success = db_config.execute_query(query_nlp_success)
        active_sessions = db_config.execute_query(query_active_sessions)
        messages_today = db_config.execute_query(query_messages_today)
        nps_data = db_config.execute_query(query_nps)
        
        # Construire la réponse
        stats = {
            'avg_response_time': round(
                response_time[0]['avg_response_time_ms'] if response_time else 500, 
                2
            ),
            'nlp_success_rate': round(
                nlp_success[0]['nlp_success_rate'] if nlp_success else 0, 
                1
            ),
            'active_sessions': active_sessions[0]['active_sessions'] if active_sessions else 0,
            'messages_today': messages_today[0]['messages_today'] if messages_today else 0,
            'nps_score': round(
                nps_data[0]['nps_score'] if nps_data else 0, 
                1
            ),
            'system_load': 0,
            'timestamp': datetime.now().isoformat()
        }
        
        logger.info(
            f"✅ Performance: {stats['avg_response_time']}ms, "
            f"NLP: {stats['nlp_success_rate']}%, "
            f"NPS: {stats['nps_score']}"
        )
        
        return jsonify({
            'success': True,
            'data': stats
        }), 200
        
    except Exception as e:
        logger.error(f"❌ Erreur performance système: {e}", exc_info=True)
        return jsonify({
            'success': False, 
            'error': str(e)
        }), 500

# ============================================================================
# ✅ CORRECTION : STATISTIQUES INTENTIONS
# ============================================================================

@analytics_bp.route('/intents', methods=['GET'])
def get_intent_stats():
    """Statistiques des intentions détectées"""
    try:
        query = """
        SELECT 
            COALESCE(intention_detectee, 'non_detectee') as intention,
            COUNT(*) as count,
            AVG(confiance_score) as avg_confidence
        FROM messages
        WHERE date_message >= NOW() - INTERVAL '7 days'
          AND expediteur = 'user'
        GROUP BY intention_detectee
        ORDER BY count DESC
        LIMIT 10
        """
        
        stats = db_config.execute_query(query)
        
        return jsonify({
            'success': True, 
            'data': stats or []
        }), 200
        
    except Exception as e:
        logger.error(f"❌ Erreur get_intent_stats: {e}", exc_info=True)
        return jsonify({
            'success': False, 
            'error': str(e)
        }), 500

# ============================================================================
# ✅ CORRECTION : STATISTIQUES FRAUDE
# ============================================================================

@analytics_bp.route('/fraud', methods=['GET'])
def get_fraud_stats():
    """Statistiques de fraude"""
    try:
        query = """
        SELECT 
            COUNT(*) FILTER (WHERE statut = 'nouvelle') as nouvelles,
            COUNT(*) FILTER (WHERE statut = 'en_cours') as en_cours,
            COUNT(*) FILTER (WHERE statut = 'traitee') as traitees,
            COUNT(*) FILTER (WHERE niveau_risque = 'critique') as critiques,
            COUNT(*) FILTER (WHERE niveau_risque = 'eleve') as elevees,
            COUNT(*) as total
        FROM alertes_fraude
        WHERE date_alerte >= NOW() - INTERVAL '30 days'
        """
        
        stats = db_config.execute_query(query)
        
        return jsonify({
            'success': True, 
            'data': stats[0] if stats else {}
        }), 200
        
    except Exception as e:
        logger.error(f"❌ Erreur get_fraud_stats: {e}", exc_info=True)
        return jsonify({
            'success': False, 
            'error': str(e)
        }), 500

# ============================================================================
# ✅ FEEDBACK DASHBOARD (déjà OK)
# ============================================================================

@analytics_bp.route('/feedback/dashboard', methods=['GET'])
@admin_required
def get_feedback_dashboard():
    """Dashboard complet des feedbacks utilisateurs"""
    try:
        logger.info("📊 Chargement dashboard feedback...")
        
        # Stats des 7 derniers jours
        stats_query = """
        SELECT 
            COUNT(*) as total_feedbacks,
            AVG(satisfaction_globale) as satisfaction_moyenne,
            AVG(facilite_utilisation) as facilite_moyenne,
            AVG(utilite) as utilite_moyenne,
            (
                COUNT(CASE WHEN satisfaction_globale >= 4 THEN 1 END)::float / 
                NULLIF(COUNT(*), 0) * 100 - 
                COUNT(CASE WHEN satisfaction_globale <= 2 THEN 1 END)::float / 
                NULLIF(COUNT(*), 0) * 100
            ) as nps_score
        FROM feedback_session
        WHERE date_feedback >= NOW() - INTERVAL '7 days'
        """
        
        stats_result = db_config.execute_query(stats_query)
        
        stats_7j = {
            'total_feedbacks': 0,
            'satisfaction_moyenne': 0,
            'facilite_moyenne': 0,
            'utilite_moyenne': 0,
            'nps_score': 0
        }
        
        if stats_result and len(stats_result) > 0:
            row = stats_result[0]
            stats_7j = {
                'total_feedbacks': row.get('total_feedbacks', 0) or 0,
                'satisfaction_moyenne': round(row.get('satisfaction_moyenne', 0) or 0, 2),
                'facilite_moyenne': round(row.get('facilite_moyenne', 0) or 0, 2),
                'utilite_moyenne': round(row.get('utilite_moyenne', 0) or 0, 2),
                'nps_score': round(row.get('nps_score', 0) or 0, 1)
            }
        
        # Feedbacks négatifs récents
        feedbacks_query = """
        SELECT 
            fs.feedback_session_id,
            fs.session_id,
            fs.satisfaction_globale,
            fs.facilite_utilisation,
            fs.utilite,
            fs.commentaire,
            fs.date_feedback,
            c.client_id,
            c.nom,
            c.prenom,
            c.email
        FROM feedback_session fs
        LEFT JOIN sessions_conversation s ON fs.session_id = s.session_id
        LEFT JOIN clients c ON s.client_id = c.client_id
        WHERE fs.satisfaction_globale <= 2
        ORDER BY fs.date_feedback DESC
        LIMIT 20
        """
        
        feedbacks_negatifs = db_config.execute_query(feedbacks_query) or []
        
        # Suggestions récentes
        suggestions_query = """
        SELECT 
            fs.feedback_session_id,
            fs.session_id,
            fs.suggestions,
            fs.date_feedback,
            c.client_id,
            c.email,
            c.nom,
            c.prenom
        FROM feedback_session fs
        LEFT JOIN sessions_conversation s ON fs.session_id = s.session_id
        LEFT JOIN clients c ON s.client_id = c.client_id
        WHERE fs.suggestions IS NOT NULL 
          AND TRIM(fs.suggestions) != ''
        ORDER BY fs.date_feedback DESC
        LIMIT 10
        """
        
        suggestions = db_config.execute_query(suggestions_query) or []
        
        logger.info(f"✅ Dashboard feedback: {stats_7j['total_feedbacks']} feedbacks")
        
        return jsonify({
            'success': True,
            'data': {
                'stats_7j': stats_7j,
                'feedbacks_negatifs': {
                    'count': len(feedbacks_negatifs),
                    'data': feedbacks_negatifs
                },
                'suggestions_recentes': {
                    'count': len(suggestions),
                    'data': suggestions
                }
            }
        }), 200
        
    except Exception as e:
        logger.error(f"❌ Erreur dashboard feedback: {e}", exc_info=True)
        return jsonify({
            'success': False, 
            'error': str(e)
        }), 500

# ============================================================================
# ROUTES SUPPLÉMENTAIRES
# ============================================================================

@analytics_bp.route('/performance', methods=['GET'])
def get_performance():
    """Métriques de performance (legacy)"""
    try:
        date_debut = request.args.get('date_debut', 
            (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d'))
        date_fin = request.args.get('date_fin', 
            datetime.now().strftime('%Y-%m-%d'))
        
        metrics = analytics_service.get_performance_metrics(date_debut, date_fin)
        return jsonify({'success': True, 'data': metrics}), 200
    except Exception as e:
        logger.error(f"Erreur get_performance: {e}", exc_info=True)
        return jsonify({'success': False, 'error': str(e)}), 500

@analytics_bp.route('/feedback/details/<int:feedback_id>', methods=['GET'])
@admin_required
def get_feedback_details(feedback_id):
    """Détails d'un feedback spécifique"""
    try:
        query = """
        SELECT 
            fs.*,
            s.session_token,
            s.date_debut as session_date,
            c.nom,
            c.prenom,
            c.email,
            c.telephone
        FROM feedback_session fs
        JOIN sessions_conversation s ON fs.session_id = s.session_id
        LEFT JOIN clients c ON s.client_id = c.client_id
        WHERE fs.feedback_session_id = %s
        """
        
        result = db_config.execute_query(query, [feedback_id])
        
        if not result:
            return jsonify({
                'success': False,
                'error': 'Feedback introuvable'
            }), 404
        
        return jsonify({
            'success': True,
            'data': result[0]
        }), 200
        
    except Exception as e:
        logger.error(f"Erreur get_feedback_details: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500