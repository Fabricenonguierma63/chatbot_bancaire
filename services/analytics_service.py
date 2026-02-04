# services/analytics_service.py - VERSION CORRIGÉE AVEC FEEDBACK_UTILISATEUR
from config.database import db_config
from utils.logger import logger
from datetime import datetime, timedelta

class AnalyticsService:
    """
    Service d'analyse et de statistiques
    Utilise feedback_utilisateur et sessions_conversation
    """
    
    # Mapping des types de transaction (DB → Frontend)
    TYPE_MAPPING = {
        'credit': 'depot',
        'debit': 'retrait',
        'virement': 'virement',
        'transfert': 'virement'
    }
    
    def __init__(self):
        self.db = db_config
    
    # ========================================================================
    # STATISTIQUES GLOBALES - CORRIGÉ
    # ========================================================================
    
    def get_global_stats(self):
        """
        Statistiques globales - VERSION CORRIGÉE
        Utilise feedback_utilisateur au lieu de feedback
        """
        try:
            query = """
            SELECT 
                (SELECT COUNT(*) FROM sessions_conversation
                 WHERE date_debut >= CURRENT_DATE - INTERVAL '7 days') as sessions_7j,
                (SELECT COUNT(*) FROM messages 
                 WHERE date_message >= CURRENT_DATE - INTERVAL '7 days') as messages_7j,
                (SELECT COUNT(*) FROM clients WHERE is_active = TRUE) as total_clients,
                (SELECT AVG(satisfaction) FROM feedback_utilisateur 
                 WHERE created_at >= CURRENT_DATE - INTERVAL '30 days') as satisfaction_moyenne,
                (SELECT COUNT(*) FROM alertes_fraude 
                 WHERE statut IN ('nouvelle', 'en_cours')) as alertes_fraude,
                (SELECT COUNT(*) FROM escalations 
                 WHERE statut IN ('en_attente', 'en_cours')) as escalations_en_attente
            """
            
            result = self.db.execute_query(query)
            
            if result:
                stats = result[0]
                # Calculer le total des alertes actives
                stats['alertes_actives'] = (
                    (stats.get('alertes_fraude') or 0) + 
                    (stats.get('escalations_en_attente') or 0)
                )
                return stats
            
            return self._get_default_stats()
            
        except Exception as e:
            logger.error(f"Erreur get_global_stats: {e}", exc_info=True)
            return self._get_default_stats()
    
    def _get_default_stats(self):
        """Statistiques par défaut en cas d'erreur"""
        return {
            'sessions_7j': 0,
            'messages_7j': 0,
            'total_clients': 0,
            'satisfaction_moyenne': 0,
            'alertes_actives': 0,
            'alertes_fraude': 0,
            'escalations_en_attente': 0
        }
    
    # ========================================================================
    # MÉTRIQUES DE PERFORMANCE - CORRIGÉ
    # ========================================================================
    
    def get_performance_metrics(self, date_debut, date_fin):
        """
        Métriques de performance - VERSION CORRIGÉE
        Utilise feedback_utilisateur
        """
        try:
            # Essayer d'abord avec la vue
            try:
                query = """
                SELECT * FROM metriques_performance
                WHERE date_metrique BETWEEN %s AND %s
                ORDER BY date_metrique DESC
                """
                result = self.db.execute_query(query, [date_debut, date_fin])
                
                if result:
                    return result
            except Exception:
                pass  # Vue n'existe pas, on calcule manuellement
            
            # Calcul manuel si la vue n'existe pas - CORRIGÉ
            manual_query = """
            SELECT 
                DATE(s.date_debut) as date_metrique,
                COUNT(DISTINCT s.session_id) as sessions_count,
                COUNT(m.message_id) as messages_count,
                AVG(EXTRACT(EPOCH FROM (m.date_message - LAG(m.date_message) OVER (PARTITION BY s.session_id ORDER BY m.date_message)))) as avg_response_time,
                AVG(f.satisfaction) as satisfaction_score,
                COUNT(CASE WHEN e.escalation_id IS NOT NULL THEN 1 END) as escalations_count
            FROM sessions_conversation s
            LEFT JOIN messages m ON s.session_id = m.session_id
            LEFT JOIN feedback_utilisateur f ON s.session_id = f.session_id
            LEFT JOIN escalations e ON s.session_id = e.session_id
            WHERE s.date_debut BETWEEN %s AND %s
            GROUP BY DATE(s.date_debut)
            ORDER BY date_metrique DESC
            """
            
            return self.db.execute_query(manual_query, [date_debut, date_fin]) or []
            
        except Exception as e:
            logger.error(f"Erreur get_performance_metrics: {e}", exc_info=True)
            return []
    
    # ========================================================================
    # STATISTIQUES DES INTENTIONS
    # ========================================================================
    
    def get_intent_statistics(self):
        """
        Statistiques des intentions - VERSION AMÉLIORÉE
        Utilise la vue si elle existe, sinon calcule
        """
        try:
            # Essayer avec la vue
            try:
                query = """
                SELECT * FROM vue_analyse_intentions
                LIMIT 20
                """
                result = self.db.execute_query(query)
                
                if result:
                    return result
            except Exception:
                pass
            
            # Calcul manuel
            manual_query = """
            SELECT 
                intention_detectee,
                COUNT(*) as nombre_occurrences,
                AVG(confiance_score) as confiance_score_moyen,
                COUNT(CASE WHEN confiance_score < 0.6 THEN 1 END) as faible_confiance,
                MAX(date_message) as derniere_utilisation
            FROM messages
            WHERE intention_detectee IS NOT NULL
                AND date_message >= CURRENT_DATE - INTERVAL '30 days'
            GROUP BY intention_detectee
            ORDER BY nombre_occurrences DESC
            LIMIT 20
            """
            
            return self.db.execute_query(manual_query) or []
            
        except Exception as e:
            logger.error(f"Erreur get_intent_statistics: {e}", exc_info=True)
            return []
    
    # ========================================================================
    # STATISTIQUES DE FRAUDE
    # ========================================================================
    
    def get_fraud_statistics(self):
        """
        Statistiques de fraude - VERSION AMÉLIORÉE
        Utilise la vue si elle existe, sinon calcule
        """
        try:
            # Essayer avec la vue
            try:
                query = """
                SELECT * FROM vue_dashboard_fraude
                LIMIT 30
                """
                result = self.db.execute_query(query)
                
                if result:
                    return result
            except Exception:
                pass
            
            # Calcul manuel
            manual_query = """
            SELECT 
                af.alerte_id,
                af.type_alerte,
                af.score_risque,
                af.statut,
                af.date_alerte,
                t.transaction_id,
                t.montant,
                t.type_transaction,
                cb.numero_compte,
                c.nom,
                c.prenom
            FROM alertes_fraude af
            LEFT JOIN transactions t ON af.transaction_id = t.transaction_id
            LEFT JOIN comptes_bancaires cb ON t.compte_id = cb.compte_id
            LEFT JOIN clients c ON cb.client_id = c.client_id
            WHERE af.date_alerte >= CURRENT_DATE - INTERVAL '30 days'
            ORDER BY af.date_alerte DESC
            LIMIT 30
            """
            
            return self.db.execute_query(manual_query) or []
            
        except Exception as e:
            logger.error(f"Erreur get_fraud_statistics: {e}", exc_info=True)
            return []
    
    # ========================================================================
    # STATISTIQUES CLIENTS
    # ========================================================================
    
    def get_clients_statistics(self):
        """Statistiques détaillées sur les clients"""
        try:
            query = """
            SELECT 
                COUNT(*) as total_clients,
                COUNT(CASE WHEN is_active = TRUE THEN 1 END) as clients_actifs,
                COUNT(CASE WHEN date_creation >= CURRENT_DATE - INTERVAL '30 days' THEN 1 END) as nouveaux_30j,
                COUNT(CASE WHEN derniere_connexion >= CURRENT_DATE - INTERVAL '7 days' THEN 1 END) as actifs_7j
            FROM clients
            """
            
            result = self.db.execute_query(query)
            return result[0] if result else {}
            
        except Exception as e:
            logger.error(f"Erreur get_clients_statistics: {e}")
            return {}
    
    # ========================================================================
    # STATISTIQUES TRANSACTIONS - AVEC MAPPING
    # ========================================================================
    
    def map_transaction_type(self, db_type):
        """Convertir le type DB en type frontend"""
        return self.TYPE_MAPPING.get(db_type, db_type)
    
    def get_transactions_statistics(self, period_days=30):
        """Statistiques sur les transactions avec mapping des types"""
        try:
            query = """
            SELECT 
                type_transaction as db_type,
                COUNT(*) as count,
                SUM(montant) as total_amount,
                AVG(montant) as avg_amount,
                MAX(montant) as max_amount,
                MIN(montant) as min_amount,
                COUNT(CASE WHEN statut = 'effectue' THEN 1 END) as completed_count
            FROM transactions
            WHERE date_transaction >= CURRENT_DATE - INTERVAL '%s days'
            GROUP BY type_transaction
            ORDER BY count DESC
            """
            
            results = self.db.execute_query(query, [period_days])
            
            # Appliquer le mapping des types
            stats = []
            for row in results:
                stats.append({
                    'type': self.map_transaction_type(row['db_type']),
                    'db_type': row['db_type'],
                    'count': row['count'],
                    'total_amount': float(row['total_amount']) if row['total_amount'] else 0,
                    'avg_amount': float(row['avg_amount']) if row['avg_amount'] else 0,
                    'max_amount': float(row['max_amount']) if row['max_amount'] else 0,
                    'min_amount': float(row['min_amount']) if row['min_amount'] else 0,
                    'completed_count': row['completed_count']
                })
            
            return stats
            
        except Exception as e:
            logger.error(f"Erreur get_transactions_statistics: {e}")
            return []
    
    # ========================================================================
    # STATISTIQUES COMPTES
    # ========================================================================
    
    def get_accounts_statistics(self):
        """Statistiques sur les comptes bancaires"""
        try:
            query = """
            SELECT 
                type_compte,
                COUNT(*) as count,
                SUM(solde) as total_balance,
                AVG(solde) as avg_balance,
                COUNT(CASE WHEN statut = 'actif' THEN 1 END) as active_count
            FROM comptes_bancaires
            GROUP BY type_compte
            ORDER BY count DESC
            """
            
            return self.db.execute_query(query) or []
            
        except Exception as e:
            logger.error(f"Erreur get_accounts_statistics: {e}")
            return []
    
    # ========================================================================
    # ÉVOLUTION DES MÉTRIQUES
    # ========================================================================
    
    def get_evolution_metrics(self):
        """Calculer l'évolution des métriques (vs période précédente)"""
        try:
            query = """
            SELECT 
                -- Sessions
                COUNT(CASE WHEN date_debut >= CURRENT_DATE - INTERVAL '7 days' THEN 1 END) as sessions_current,
                COUNT(CASE WHEN date_debut >= CURRENT_DATE - INTERVAL '14 days' 
                    AND date_debut < CURRENT_DATE - INTERVAL '7 days' THEN 1 END) as sessions_previous,
                
                -- Messages
                (SELECT COUNT(*) FROM messages 
                 WHERE date_message >= CURRENT_DATE - INTERVAL '7 days') as messages_current,
                (SELECT COUNT(*) FROM messages 
                 WHERE date_message >= CURRENT_DATE - INTERVAL '14 days'
                 AND date_message < CURRENT_DATE - INTERVAL '7 days') as messages_previous,
                
                -- Clients actifs
                (SELECT COUNT(*) FROM clients 
                 WHERE derniere_connexion >= CURRENT_DATE - INTERVAL '7 days') as clients_current,
                (SELECT COUNT(*) FROM clients 
                 WHERE derniere_connexion >= CURRENT_DATE - INTERVAL '14 days'
                 AND derniere_connexion < CURRENT_DATE - INTERVAL '7 days') as clients_previous
            FROM sessions_conversation
            """
            
            result = self.db.execute_query(query)
            
            if result:
                data = result[0]
                
                # Calculer les pourcentages
                evolution = {}
                
                for metric in ['sessions', 'messages', 'clients']:
                    current = data.get(f'{metric}_current', 0) or 0
                    previous = data.get(f'{metric}_previous', 0) or 0
                    
                    if previous > 0:
                        pct_change = ((current - previous) / previous) * 100
                        evolution[metric] = {
                            'current': current,
                            'previous': previous,
                            'pct_change': round(pct_change, 1),
                            'direction': 'up' if pct_change > 0 else 'down' if pct_change < 0 else 'stable'
                        }
                    else:
                        evolution[metric] = {
                            'current': current,
                            'previous': previous,
                            'pct_change': 0,
                            'direction': 'stable'
                        }
                
                return evolution
            
            return {}
            
        except Exception as e:
            logger.error(f"Erreur get_evolution_metrics: {e}")
            return {}
    
    # ========================================================================
    # VUE D'ENSEMBLE DASHBOARD
    # ========================================================================
    
    def get_dashboard_overview(self):
        """
        Vue d'ensemble complète pour le dashboard admin
        Combine toutes les statistiques importantes
        """
        try:
            return {
                'stats': self.get_global_stats(),
                'evolution': self.get_evolution_metrics(),
                'performance': self.get_performance_metrics(
                    (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d'),
                    datetime.now().strftime('%Y-%m-%d')
                ),
                'intents': self.get_intent_statistics()[:10],
                'fraud': self.get_fraud_statistics()[:10],
                'transactions': self.get_transactions_statistics(7),
                'accounts': self.get_accounts_statistics(),
                'clients': self.get_clients_statistics()
            }
        except Exception as e:
            logger.error(f"Erreur get_dashboard_overview: {e}", exc_info=True)
            return {
                'stats': self._get_default_stats(),
                'error': str(e)
            }
    
    # ========================================================================
    # ANALYSE DES SESSIONS
    # ========================================================================
    
    def get_sessions_analysis(self, period_days=30):
        """Analyse détaillée des sessions"""
        try:
            query = """
            SELECT 
                DATE(date_debut) as date,
                COUNT(*) as total_sessions,
                COUNT(CASE WHEN statut = 'active' THEN 1 END) as active_sessions,
                COUNT(CASE WHEN statut = 'terminee' THEN 1 END) as completed_sessions,
                AVG(EXTRACT(EPOCH FROM (date_fin - date_debut))/60) as avg_duration_minutes
            FROM sessions_conversation
            WHERE date_debut >= CURRENT_DATE - INTERVAL '%s days'
            GROUP BY DATE(date_debut)
            ORDER BY date DESC
            """
            
            return self.db.execute_query(query, [period_days]) or []
            
        except Exception as e:
            logger.error(f"Erreur get_sessions_analysis: {e}")
            return []