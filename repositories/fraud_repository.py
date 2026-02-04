# repositories/fraud_repository.py
"""Repository pour la gestion de la détection de fraude"""
from config.database import db_config
from typing import List, Dict, Optional
import json

class FraudRepository:
    """Repository pour les opérations de détection de fraude"""
    
    def __init__(self):
        pass
    
    def analyze_transaction(self, transaction_id: int) -> Dict:
        """
        Analyser une transaction pour détecter la fraude
        
        Args:
            transaction_id: ID de la transaction
            
        Returns:
            Dict avec score_fraude, alertes, etc.
        """
        try:
            # Appeler la fonction PostgreSQL de calcul de score
            result = db_config.call_function(
                'calculer_score_fraude',
                [transaction_id]
            )
            
            if result:
                score = float(result[0]['calculer_score_fraude'])
                
                # Récupérer les détails de la transaction
                query_details = """
                SELECT 
                    t.transaction_id,
                    t.montant,
                    t.type_transaction,
                    t.date_transaction,
                    t.score_fraude,
                    t.statut,
                    c.numero_compte,
                    cl.nom,
                    cl.prenom
                FROM transactions t
                JOIN comptes_bancaires c ON t.compte_id = c.compte_id
                JOIN clients cl ON c.client_id = cl.client_id
                WHERE t.transaction_id = %s
                """
                details = db_config.execute_query(query_details, [transaction_id])
                
                return {
                    'transaction_id': transaction_id,
                    'score_fraude': score,
                    'alerte_creee': score >= 0.70,
                    'details': details[0] if details else None
                }
            
            return {
                'transaction_id': transaction_id,
                'score_fraude': 0.0,
                'alerte_creee': False,
                'error': 'Transaction introuvable'
            }
            
        except Exception as e:
            print(f"Erreur lors de l'analyse de fraude: {str(e)}")
            return {
                'transaction_id': transaction_id,
                'score_fraude': 0.0,
                'alerte_creee': False,
                'error': str(e)
            }
    
    def get_active_alerts(self) -> List[Dict]:
        """
        Obtenir toutes les alertes de fraude actives
        
        Returns:
            Liste des alertes actives
        """
        query = """
        SELECT 
            af.alerte_id,
            af.transaction_id,
            af.score_fraude,
            af.statut,
            af.date_alerte,
            af.commentaire,
            t.montant,
            t.type_transaction,
            t.date_transaction,
            c.numero_compte,
            cl.nom,
            cl.prenom,
            cl.email
        FROM alertes_fraude af
        JOIN transactions t ON af.transaction_id = t.transaction_id
        JOIN comptes_bancaires c ON t.compte_id = c.compte_id
        JOIN clients cl ON c.client_id = cl.client_id
        WHERE af.statut IN ('nouvelle', 'en_cours')
        ORDER BY af.date_alerte DESC
        LIMIT 50
        """
        
        try:
            return db_config.execute_query(query)
        except Exception as e:
            print(f"Erreur lors de la récupération des alertes: {str(e)}")
            return []
    
    def get_alert_by_id(self, alerte_id: int) -> Optional[Dict]:
        """
        Obtenir une alerte spécifique
        
        Args:
            alerte_id: ID de l'alerte
            
        Returns:
            Détails de l'alerte ou None
        """
        query = """
        SELECT 
            af.*,
            t.montant,
            t.type_transaction,
            t.date_transaction,
            t.description,
            c.numero_compte,
            cl.nom,
            cl.prenom,
            cl.email,
            cl.client_id
        FROM alertes_fraude af
        JOIN transactions t ON af.transaction_id = t.transaction_id
        JOIN comptes_bancaires c ON t.compte_id = c.compte_id
        JOIN clients cl ON c.client_id = cl.client_id
        WHERE af.alerte_id = %s
        """
        
        try:
            result = db_config.execute_query(query, [alerte_id])
            return result[0] if result else None
        except Exception as e:
            print(f"Erreur lors de la récupération de l'alerte: {str(e)}")
            return None
    
    def update_alert_status(
        self, 
        alerte_id: int, 
        status: str, 
        comment: Optional[str] = None
    ) -> bool:
        """
        Mettre à jour le statut d'une alerte
        
        Args:
            alerte_id: ID de l'alerte
            status: Nouveau statut ('en_cours', 'validée', 'rejetée', 'faux_positif')
            comment: Commentaire optionnel
            
        Returns:
            True si succès, False sinon
        """
        # Valider le statut
        valid_statuses = ['nouvelle', 'en_cours', 'validée', 'rejetée', 'faux_positif']
        if status not in valid_statuses:
            raise ValueError(f"Statut invalide. Doit être l'un de: {valid_statuses}")
        
        query = """
        UPDATE alertes_fraude
        SET statut = %s,
            commentaire = COALESCE(%s, commentaire)
        WHERE alerte_id = %s
        """
        
        try:
            rows_affected = db_config.execute_query(
                query, 
                [status, comment, alerte_id],
                fetch=False
            )
            return rows_affected > 0
        except Exception as e:
            print(f"Erreur lors de la mise à jour de l'alerte: {str(e)}")
            return False
    
    def get_fraud_statistics(self, days: int = 30) -> Dict:
        """
        Obtenir les statistiques de fraude sur une période
        
        Args:
            days: Nombre de jours à analyser
            
        Returns:
            Dictionnaire avec les statistiques
        """
        query = """
        SELECT 
            COUNT(*) as total_alertes,
            COUNT(CASE WHEN statut = 'nouvelle' THEN 1 END) as nouvelles,
            COUNT(CASE WHEN statut = 'en_cours' THEN 1 END) as en_cours,
            COUNT(CASE WHEN statut = 'validée' THEN 1 END) as confirmees,
            COUNT(CASE WHEN statut = 'rejetée' THEN 1 END) as rejetees,
            COUNT(CASE WHEN statut = 'faux_positif' THEN 1 END) as faux_positifs,
            AVG(score_fraude) as score_moyen,
            MAX(score_fraude) as score_max,
            MIN(score_fraude) as score_min
        FROM alertes_fraude
        WHERE date_alerte >= CURRENT_DATE - INTERVAL '%s days'
        """
        
        try:
            result = db_config.execute_query(query, [days])
            return result[0] if result else {}
        except Exception as e:
            print(f"Erreur lors de la récupération des statistiques: {str(e)}")
            return {}
    
    def get_fraud_trends(self, days: int = 30) -> List[Dict]:
        """
        Obtenir les tendances de fraude par jour
        
        Args:
            days: Nombre de jours à analyser
            
        Returns:
            Liste des statistiques par jour
        """
        query = """
        SELECT 
            DATE(date_alerte) as date,
            COUNT(*) as nombre_alertes,
            AVG(score_fraude) as score_moyen,
            COUNT(CASE WHEN statut = 'validée' THEN 1 END) as fraudes_confirmees,
            COUNT(CASE WHEN statut = 'faux_positif' THEN 1 END) as faux_positifs
        FROM alertes_fraude
        WHERE date_alerte >= CURRENT_DATE - INTERVAL '%s days'
        GROUP BY DATE(date_alerte)
        ORDER BY date DESC
        """
        
        try:
            return db_config.execute_query(query, [days])
        except Exception as e:
            print(f"Erreur lors de la récupération des tendances: {str(e)}")
            return []
    
    def get_fraud_rules(self) -> List[Dict]:
        """
        Obtenir toutes les règles de détection de fraude
        
        Returns:
            Liste des règles
        """
        query = """
        SELECT 
            regle_id,
            nom_regle,
            description,
            type_regle,
            conditions,
            score_impact,
            seuil_declenchement
        FROM regles_fraude
        ORDER BY score_impact DESC
        """
        
        try:
            return db_config.execute_query(query)
        except Exception as e:
            print(f"Erreur lors de la récupération des règles: {str(e)}")
            return []
    
    def get_high_risk_transactions(self, limit: int = 10) -> List[Dict]:
        """
        Obtenir les transactions à haut risque (score > 0.70)
        
        Args:
            limit: Nombre maximum de résultats
            
        Returns:
            Liste des transactions à risque
        """
        query = """
        SELECT 
            t.transaction_id,
            t.montant,
            t.type_transaction,
            t.date_transaction,
            t.score_fraude,
            t.statut,
            t.description,
            c.numero_compte,
            cl.nom,
            cl.prenom,
            cl.email
        FROM transactions t
        JOIN comptes_bancaires c ON t.compte_id = c.compte_id
        JOIN clients cl ON c.client_id = cl.client_id
        WHERE t.score_fraude >= 0.70
        AND t.date_transaction >= CURRENT_DATE - INTERVAL '7 days'
        ORDER BY t.score_fraude DESC, t.date_transaction DESC
        LIMIT %s
        """
        
        try:
            return db_config.execute_query(query, [limit])
        except Exception as e:
            print(f"Erreur lors de la récupération des transactions à risque: {str(e)}")
            return []
    
    def create_manual_alert(
        self, 
        transaction_id: int, 
        score: float, 
        comment: str
    ) -> Optional[int]:
        """
        Créer une alerte manuelle
        
        Args:
            transaction_id: ID de la transaction
            score: Score de fraude (0-1)
            comment: Commentaire explicatif
            
        Returns:
            ID de l'alerte créée ou None
        """
        if not (0 <= score <= 1):
            raise ValueError("Le score doit être entre 0 et 1")
        
        query = """
        INSERT INTO alertes_fraude (
            transaction_id, 
            score_fraude, 
            statut, 
            commentaire
        )
        VALUES (%s, %s, 'nouvelle', %s)
        RETURNING alerte_id
        """
        
        try:
            result = db_config.execute_query(
                query, 
                [transaction_id, score, comment]
            )
            return result[0]['alerte_id'] if result else None
        except Exception as e:
            print(f"Erreur lors de la création de l'alerte manuelle: {str(e)}")
            return None