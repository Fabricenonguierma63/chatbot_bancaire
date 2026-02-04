# services/feedback_service.py
from config.database import db_config
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import json

class FeedbackService:
    """Service de gestion des feedbacks et satisfaction utilisateur"""
    
    def __init__(self):
        self.repository = FeedbackRepository()
    
    def ajouter_feedback_message(
        self, 
        session_id: int,
        message_id: int,
        pertinence: int,
        satisfaction: int,
        commentaire: Optional[str] = None
    ) -> Dict:
        """
        Ajouter un feedback pour un message spécifique
        
        Args:
            session_id: ID de la session
            message_id: ID du message
            pertinence: Note de pertinence (1-5)
            satisfaction: Note de satisfaction (1-5)
            commentaire: Commentaire optionnel
            
        Returns:
            Résultat de l'opération
        """
        try:
            # Valider les notes
            if not (1 <= pertinence <= 5):
                return {'success': False, 'error': 'Pertinence doit être entre 1 et 5'}
            
            if not (1 <= satisfaction <= 5):
                return {'success': False, 'error': 'Satisfaction doit être entre 1 et 5'}
            
            # Enregistrer le feedback
            feedback_id = self.repository.ajouter_feedback_message(
                session_id, message_id, pertinence, satisfaction, commentaire
            )
            
            # Mettre à jour les statistiques
            self._mettre_a_jour_statistiques()
            
            return {
                'success': True,
                'feedback_id': feedback_id,
                'message': 'Merci pour votre retour !'
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def ajouter_feedback_session(
        self,
        session_id: int,
        satisfaction_globale: int,
        facilite_utilisation: int,
        utilite: int,
        commentaire: Optional[str] = None,
        suggestions: Optional[str] = None
    ) -> Dict:
        """
        Ajouter un feedback pour une session complète
        
        Args:
            session_id: ID de la session
            satisfaction_globale: Note globale (1-5)
            facilite_utilisation: Note de facilité (1-5)
            utilite: Note d'utilité (1-5)
            commentaire: Commentaire optionnel
            suggestions: Suggestions d'amélioration
        """
        try:
            # Valider les notes
            for note, nom in [
                (satisfaction_globale, 'satisfaction_globale'),
                (facilite_utilisation, 'facilite_utilisation'),
                (utilite, 'utilite')
            ]:
                if not (1 <= note <= 5):
                    return {'success': False, 'error': f'{nom} doit être entre 1 et 5'}
            
            # Enregistrer le feedback
            feedback_id = self.repository.ajouter_feedback_session(
                session_id,
                satisfaction_globale,
                facilite_utilisation,
                utilite,
                commentaire,
                suggestions
            )
            
            # Mettre à jour la session avec le score
            self._mettre_a_jour_session_satisfaction(session_id, satisfaction_globale)
            
            return {
                'success': True,
                'feedback_id': feedback_id,
                'message': 'Merci pour votre évaluation détaillée !'
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def obtenir_statistiques_satisfaction(self, jours: int = 30) -> Dict:
        """
        Obtenir les statistiques de satisfaction sur une période
        
        Args:
            jours: Nombre de jours à analyser
            
        Returns:
            Statistiques détaillées
        """
        try:
            stats = self.repository.obtenir_statistiques_periode(jours)
            
            # Calculer les métriques clés
            taux_satisfaction = stats.get('satisfaction_moyenne', 0)
            taux_reponse = stats.get('taux_reponse_feedback', 0)
            nps_score = self._calculer_nps(stats.get('distribution_notes', {}))
            
            return {
                'success': True,
                'periode': f'{jours} derniers jours',
                'metriques': {
                    'satisfaction_moyenne': round(taux_satisfaction, 2),
                    'taux_reponse': round(taux_reponse, 2),
                    'nps_score': nps_score,
                    'total_feedbacks': stats.get('total_feedbacks', 0),
                    'total_sessions': stats.get('total_sessions', 0)
                },
                'details': {
                    'pertinence_moyenne': round(stats.get('pertinence_moyenne', 0), 2),
                    'facilite_moyenne': round(stats.get('facilite_moyenne', 0), 2),
                    'utilite_moyenne': round(stats.get('utilite_moyenne', 0), 2)
                },
                'distribution': stats.get('distribution_notes', {}),
                'tendances': self._calculer_tendances(jours)
            }
            
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def obtenir_feedbacks_recents(self, limite: int = 50) -> List[Dict]:
        """Obtenir les feedbacks les plus récents"""
        return self.repository.obtenir_feedbacks_recents(limite)
    
    def obtenir_commentaires_negatifs(self, seuil: int = 2) -> List[Dict]:
        """Obtenir les feedbacks négatifs nécessitant attention"""
        return self.repository.obtenir_feedbacks_par_seuil(seuil, 'inferieur')
    
    def obtenir_suggestions(self, limite: int = 100) -> List[Dict]:
        """Obtenir toutes les suggestions d'amélioration"""
        return self.repository.obtenir_suggestions(limite)
    
    def _calculer_nps(self, distribution: Dict) -> float:
        """
        Calculer le Net Promoter Score (NPS)
        NPS = (% Promoteurs - % Détracteurs)
        Promoteurs: 4-5, Passifs: 3, Détracteurs: 1-2
        """
        if not distribution:
            return 0.0
        
        total = sum(distribution.values())
        if total == 0:
            return 0.0
        
        promoteurs = (distribution.get(4, 0) + distribution.get(5, 0)) / total * 100
        detracteurs = (distribution.get(1, 0) + distribution.get(2, 0)) / total * 100
        
        return round(promoteurs - detracteurs, 2)
    
    def _calculer_tendances(self, jours: int) -> Dict:
        """Calculer les tendances sur la période"""
        try:
            # Comparer avec la période précédente
            stats_actuelle = self.repository.obtenir_statistiques_periode(jours)
            stats_precedente = self.repository.obtenir_statistiques_periode(jours, decalage=jours)
            
            sat_actuelle = stats_actuelle.get('satisfaction_moyenne', 0)
            sat_precedente = stats_precedente.get('satisfaction_moyenne', 0)
            
            evolution = ((sat_actuelle - sat_precedente) / sat_precedente * 100 
                        if sat_precedente > 0 else 0)
            
            return {
                'evolution_satisfaction': round(evolution, 2),
                'tendance': 'positive' if evolution > 0 else 'negative' if evolution < 0 else 'stable'
            }
        except:
            return {'evolution_satisfaction': 0, 'tendance': 'stable'}
    
    def _mettre_a_jour_session_satisfaction(self, session_id: int, score: int):
        """Mettre à jour le score de satisfaction de la session"""
        query = """
        UPDATE sessions_conversation 
        SET satisfaction_score = %s 
        WHERE session_id = %s
        """
        db_config.execute_query(query, [score, session_id], fetch=False)
    
    def _mettre_a_jour_statistiques(self):
        """Mettre à jour les statistiques globales (peut être appelé via CRON)"""
        try:
            db_config.call_function('actualiser_metriques_satisfaction')
        except:
            pass


class FeedbackRepository:
    """Repository pour les opérations de feedback"""
    
    def ajouter_feedback_message(
        self, 
        session_id: int,
        message_id: int,
        pertinence: int,
        satisfaction: int,
        commentaire: Optional[str]
    ) -> int:
        """Enregistrer un feedback sur un message"""
        query = """
        INSERT INTO feedback_utilisateur (
            session_id, message_id, pertinence, satisfaction, commentaire
        )
        VALUES (%s, %s, %s, %s, %s)
        RETURNING feedback_id
        """
        result = db_config.execute_query(
            query, 
            [session_id, message_id, pertinence, satisfaction, commentaire]
        )
        return result[0]['feedback_id'] if result else None
    
    def ajouter_feedback_session(
        self,
        session_id: int,
        satisfaction_globale: int,
        facilite_utilisation: int,
        utilite: int,
        commentaire: Optional[str],
        suggestions: Optional[str]
    ) -> int:
        """Enregistrer un feedback sur une session complète"""
        query = """
        INSERT INTO feedback_session (
            session_id, satisfaction_globale, facilite_utilisation, 
            utilite, commentaire, suggestions
        )
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING feedback_session_id
        """
        result = db_config.execute_query(
            query,
            [session_id, satisfaction_globale, facilite_utilisation, 
             utilite, commentaire, suggestions]
        )
        return result[0]['feedback_session_id'] if result else None
    
    def obtenir_statistiques_periode(self, jours: int, decalage: int = 0) -> Dict:
        """Obtenir les statistiques sur une période"""
        query = """
        WITH periode AS (
            SELECT 
                CURRENT_DATE - INTERVAL '%s days' - INTERVAL '%s days' AS date_debut,
                CURRENT_DATE - INTERVAL '%s days' AS date_fin
        )
        SELECT 
            COUNT(DISTINCT fs.session_id) as total_sessions,
            COUNT(fs.feedback_session_id) as total_feedbacks,
            ROUND(AVG(fs.satisfaction_globale), 2) as satisfaction_moyenne,
            ROUND(AVG(fs.facilite_utilisation), 2) as facilite_moyenne,
            ROUND(AVG(fs.utilite), 2) as utilite_moyenne,
            ROUND(AVG(fu.pertinence), 2) as pertinence_moyenne,
            ROUND(
                COUNT(fs.feedback_session_id)::DECIMAL / 
                NULLIF(COUNT(DISTINCT fs.session_id), 0) * 100, 
                2
            ) as taux_reponse_feedback,
            COUNT(CASE WHEN fs.satisfaction_globale = 1 THEN 1 END) as note_1,
            COUNT(CASE WHEN fs.satisfaction_globale = 2 THEN 1 END) as note_2,
            COUNT(CASE WHEN fs.satisfaction_globale = 3 THEN 1 END) as note_3,
            COUNT(CASE WHEN fs.satisfaction_globale = 4 THEN 1 END) as note_4,
            COUNT(CASE WHEN fs.satisfaction_globale = 5 THEN 1 END) as note_5
        FROM periode p
        CROSS JOIN sessions_conversation s
        LEFT JOIN feedback_session fs ON s.session_id = fs.session_id
        LEFT JOIN feedback_utilisateur fu ON s.session_id = fu.session_id
        WHERE s.date_debut BETWEEN p.date_debut AND p.date_fin
        """
        
        result = db_config.execute_query(query, [jours + decalage, decalage, decalage])
        
        if result:
            row = result[0]
            return {
                **row,
                'distribution_notes': {
                    1: row.get('note_1', 0),
                    2: row.get('note_2', 0),
                    3: row.get('note_3', 0),
                    4: row.get('note_4', 0),
                    5: row.get('note_5', 0)
                }
            }
        
        return {}
    
    def obtenir_feedbacks_recents(self, limite: int) -> List[Dict]:
        """Obtenir les feedbacks les plus récents"""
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
        return db_config.execute_query(query, [limite])
    
    def obtenir_feedbacks_par_seuil(self, seuil: int, type_comparaison: str) -> List[Dict]:
        """Obtenir les feedbacks selon un seuil"""
        operateur = '<=' if type_comparaison == 'inferieur' else '>='
        
        query = f"""
        SELECT 
            fs.*,
            s.session_token,
            c.email,
            c.nom,
            c.prenom
        FROM feedback_session fs
        JOIN sessions_conversation s ON fs.session_id = s.session_id
        LEFT JOIN clients c ON s.client_id = c.client_id
        WHERE fs.satisfaction_globale {operateur} %s
        AND fs.date_feedback >= CURRENT_DATE - INTERVAL '30 days'
        ORDER BY fs.date_feedback DESC
        LIMIT 100
        """
        return db_config.execute_query(query, [seuil])
    
    def obtenir_suggestions(self, limite: int) -> List[Dict]:
        """Obtenir les suggestions d'amélioration"""
        query = """
        SELECT 
            fs.suggestions,
            fs.commentaire,
            fs.satisfaction_globale,
            fs.date_feedback,
            c.email
        FROM feedback_session fs
        JOIN sessions_conversation s ON fs.session_id = s.session_id
        LEFT JOIN clients c ON s.client_id = c.client_id
        WHERE fs.suggestions IS NOT NULL 
        AND fs.suggestions != ''
        ORDER BY fs.date_feedback DESC
        LIMIT %s
        """
        return db_config.execute_query(query, [limite])