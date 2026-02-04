# services/fraud_detection_service.py
from repositories.fraud_repository import FraudRepository

class FraudDetectionService:
    """Service de détection de fraude"""
    
    def __init__(self):
        self.repository = FraudRepository()
    
    def analyze_transaction(self, transaction_id):
        """Analyser une transaction"""
        return self.repository.analyze_transaction(transaction_id)
    
    def get_active_alerts(self):
        """Obtenir les alertes actives"""
        return self.repository.get_active_alerts()
    
    def update_alert_status(self, alert_id, status, comment=None):
        """Mettre à jour le statut d'une alerte"""
        return self.repository.update_alert_status(alert_id, status, comment)