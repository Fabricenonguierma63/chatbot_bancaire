#!/usr/bin/env python3
"""
Script de nettoyage des sessions expirées
À exécuter via CRON toutes les heures : 0 * * * * python scripts/clean_old_sessions.py
"""
import sys
import os

# ✅ FIX : Ajouter le répertoire parent au path Python
script_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(script_dir)
sys.path.insert(0, parent_dir)

from config.database import db_config
from datetime import datetime, timedelta
from utils.logger import logger

def clean_old_sessions():
    """
    Ferme automatiquement les sessions ouvertes depuis plus de 24h
    """
    try:
        threshold = datetime.now() - timedelta(hours=24)
        
        # Compte combien de sessions vont être fermées
        count_query = """
        SELECT COUNT(*) as count
        FROM sessions_conversation
        WHERE statut = 'ouverte'
        AND date_debut < %s
        """
        result = db_config.execute_query(count_query, [threshold])
        count = result[0]['count'] if result else 0
        
        if count == 0:
            logger.info("✅ Aucune session expirée à nettoyer")
            print("✅ Aucune session expirée trouvée")
            return
        
        # Fermer les sessions expirées
        # ✅ Utiliser 'terminée' selon la contrainte chk_statut_session
        update_query = """
        UPDATE sessions_conversation 
        SET statut = 'terminée', date_fin = NOW()
        WHERE statut = 'ouverte'
        AND date_debut < %s
        """
        db_config.execute_query(update_query, [threshold], fetch=False)
        
        logger.info(f"✅ {count} session(s) expirée(s) fermée(s)")
        print(f"✅ {count} session(s) nettoyée(s)")
        
    except Exception as e:
        logger.error(f"❌ Erreur nettoyage sessions: {str(e)}", exc_info=True)
        print(f"❌ Erreur: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("=" * 60)
    print("🧹 Script de nettoyage des sessions expirées")
    print("=" * 60)
    print(f"📅 Date/Heure : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"📂 Répertoire  : {parent_dir}")
    print("-" * 60)
    
    clean_old_sessions()
    
    print("-" * 60)
    print("✅ Script terminé")
    print("=" * 60)