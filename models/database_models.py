# models/database_models.py
from datetime import datetime
from config.database import db_config

class Session:
    """Modèle pour les sessions de conversation"""
    
    @staticmethod
    def create(client_id=None, ip_address=None, user_agent=None):
        """Créer une nouvelle session"""
        result = db_config.call_function(
            'creer_session',
            [client_id, ip_address, user_agent],
            commit=True
        )
        return result[0]['creer_session'] if result else None
    
    @staticmethod
    def get_by_token(session_token):
        """Récupérer une session par son token"""
        # 🔧 FIX : Ajout de WHERE avant AND
        query = """
        SELECT * FROM sessions_conversation 
        WHERE session_token = %s
        AND statut IN ('ouverte', 'transférée')
        """
        result = db_config.execute_query(query, [session_token])
        return result[0] if result else None
    
    @staticmethod
    def terminate(session_id, satisfaction_score=None):
        """Terminer une session"""
        query = """
        UPDATE sessions_conversation 
        SET statut = 'terminée', 
            date_fin = CURRENT_TIMESTAMP,
            satisfaction_score = %s
        WHERE session_id = %s
        """
        db_config.execute_query(
            query, 
            [satisfaction_score, session_id], 
            fetch=False,
            commit=True
        )

class Message:
    """Modèle pour les messages"""
    
    @staticmethod
    def create(session_id, expediteur, contenu, intention=None, 
               entites=None, confiance=None, temps_reponse=None):
        """Enregistrer un nouveau message"""
        result = db_config.call_function(
            'enregistrer_message',
            [session_id, expediteur, contenu, intention, entites, confiance],
            commit=True
        )
        return result[0]['enregistrer_message'] if result else None
    
    @staticmethod
    def get_context(session_id, limit=10):
        """Obtenir le contexte de conversation"""
        return db_config.call_function(
            'obtenir_contexte_session',
            [session_id, limit]
        )

class Compte:
    """Modèle pour les comptes bancaires"""
    
    @staticmethod
    def get_infos(client_id, numero_compte=None):
        """Obtenir les informations du compte"""
        return db_config.call_function(
            'get_infos_compte',
            [client_id, numero_compte]
        )
    
    @staticmethod
    def get_solde(compte_id):
        """Obtenir le solde d'un compte"""
        query = "SELECT solde, devise FROM comptes_bancaires WHERE compte_id = %s"
        result = db_config.execute_query(query, [compte_id])
        return result[0] if result else None

class Transaction:
    """Modèle pour les transactions"""
    
    @staticmethod
    def get_historique(compte_id, date_debut=None, date_fin=None, limite=10):
        """Obtenir l'historique des transactions"""
        return db_config.call_function(
            'get_historique_transactions',
            [compte_id, date_debut, date_fin, limite]
        )
    
    @staticmethod
    def effectuer_virement(compte_source, compte_dest, montant, description=None):
        """Effectuer un virement"""
        result = db_config.call_function(
            'effectuer_virement',
            [compte_source, compte_dest, montant, description],
            commit=True
        )
        return result[0]['effectuer_virement'] if result else None

class Carte:
    """Modèle pour les cartes bancaires"""
    
    @staticmethod
    def bloquer(numero_carte, raison='Demande client'):
        """Bloquer une carte"""
        result = db_config.call_function(
            'bloquer_carte',
            [numero_carte, raison],
            commit=True
        )
        return result[0]['bloquer_carte'] if result else None
    
    @staticmethod
    def get_by_compte(compte_id):
        """Obtenir les cartes d'un compte"""
        query = """
        SELECT * FROM cartes_bancaires 
        WHERE compte_id = %s AND statut IN ('active', 'bloquée')
        """
        return db_config.execute_query(query, [compte_id])

class Intention:
    """Modèle pour les intentions"""
    
    @staticmethod
    def detecter(texte):
        """Détecter l'intention d'un texte"""
        return db_config.call_function('detecter_intention', [texte])
    
    @staticmethod
    def get_reponse(intention_id):
        """Obtenir une réponse prédéfinie"""
        query = """
        SELECT texte_reponse, variables 
        FROM reponses_predefinies 
        WHERE intention_id = %s AND active = TRUE
        ORDER BY priorite DESC
        LIMIT 1
        """
        result = db_config.execute_query(query, [intention_id])
        return result[0] if result else None

class Fraude:
    """Modèle pour la détection de fraude"""
    
    @staticmethod
    def calculer_score(transaction_id):
        """Calculer le score de fraude"""
        result = db_config.call_function(
            'calculer_score_fraude',
            [transaction_id]
        )
        return result[0]['calculer_score_fraude'] if result else 0.0
    
    @staticmethod
    def get_alertes_actives():
        """Obtenir les alertes actives"""
        query = """
        SELECT a.*, t.montant, t.description, c.numero_compte
        FROM alertes_fraude a
        JOIN transactions t ON a.transaction_id = t.transaction_id
        JOIN comptes_bancaires c ON t.compte_id = c.compte_id
        WHERE a.statut = 'nouvelle'
        ORDER BY a.date_alerte DESC
        """
        return db_config.execute_query(query)