# scripts/export_conversations.py
"""Script pour exporter les conversations en JSON"""
from config.database import db_config
import json
from datetime import datetime
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

def export_conversations(output_file='exports/conversations.json', limit=100):
    """Exporter les conversations"""
    
    print(f"📤 Export des {limit} dernières conversations...\n")
    
    query = """
    SELECT 
        s.session_id,
        s.date_debut,
        s.date_fin,
        s.satisfaction_score,
        json_agg(
            json_build_object(
                'message_id', m.message_id,
                'expediteur', m.expediteur,
                'contenu', m.contenu,
                'intention', m.intention_detectee,
                'confiance', m.confiance_score,
                'timestamp', m.timestamp
            ) ORDER BY m.timestamp
        ) as messages
    FROM sessions_conversation s
    LEFT JOIN messages m ON s.session_id = m.session_id
    WHERE s.date_debut >= CURRENT_DATE - INTERVAL '30 days'
    GROUP BY s.session_id
    ORDER BY s.date_debut DESC
    LIMIT %s
    """
    
    results = db_config.execute_query(query, [limit])
    
    # Convertir en format JSON sérialisable
    conversations = []
    for row in results:
        conv = {
            'session_id': row['session_id'],
            'date_debut': row['date_debut'].isoformat() if row['date_debut'] else None,
            'date_fin': row['date_fin'].isoformat() if row['date_fin'] else None,
            'satisfaction_score': row['satisfaction_score'],
            'messages': row['messages'] if row['messages'] else []
        }
        conversations.append(conv)
    
    # Créer le dossier exports s'il n'existe pas
    import os
    os.makedirs('exports', exist_ok=True)
    
    # Écrire le fichier JSON
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(conversations, f, indent=2, ensure_ascii=False)
    
    print(f"✅ {len(conversations)} conversations exportées vers {output_file}")
    
    # Statistiques
    total_messages = sum(len(c['messages']) for c in conversations)
    print(f"📊 Total de messages: {total_messages}")
    
    satisfactions = [c['satisfaction_score'] for c in conversations 
                     if c['satisfaction_score'] is not None]
    if satisfactions:
        avg_satisfaction = sum(satisfactions) / len(satisfactions)
        print(f"⭐ Satisfaction moyenne: {avg_satisfaction:.2f}/5")

if __name__ == '__main__':
    import sys
    
    output_file = 'exports/conversations.json'
    limit = 100
    
    if len(sys.argv) > 1:
        output_file = sys.argv[1]
    if len(sys.argv) > 2:
        limit = int(sys.argv[2])
    
    export_conversations(output_file, limit)