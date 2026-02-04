# scripts/init_feedback_system.py
from config.database import db_config

with open('scripts/add_feedback_system.sql', 'r', encoding='utf-8') as f:
    sql = f.read()
    
try:
    db_config.execute_query(sql, fetch=False)
    print("✅ Système de feedback créé avec succès")
except Exception as e:
    print(f"❌ Erreur : {e}")