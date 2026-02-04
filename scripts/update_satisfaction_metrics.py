#!/usr/bin/env python3
from config.database import db_config
from utils.logger import logger

def update_metrics():
    """Mettre à jour les métriques de satisfaction"""
    try:
        db_config.call_function('actualiser_metriques_satisfaction')
        logger.info("✅ Métriques de satisfaction mises à jour")
        print("✅ Métriques mises à jour avec succès")
    except Exception as e:
        logger.error(f"❌ Erreur mise à jour métriques: {e}", exc_info=True)
        print(f"❌ Erreur : {e}")

if __name__ == '__main__':
    update_metrics()