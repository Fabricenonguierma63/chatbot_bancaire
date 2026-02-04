# scripts/generate_report.py
"""Script pour générer un rapport d'activité"""
from config.database import db_config
from datetime import datetime, timedelta
import json
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

def generate_report(days=7):
    """Générer un rapport d'activité"""
    
    date_debut = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
    date_fin = datetime.now().strftime('%Y-%m-%d')
    
    print(f"📊 Rapport d'activité du {date_debut} au {date_fin}\n")
    print("=" * 60)
    
    # 1. Sessions et messages
    query_overview = """
    SELECT 
        COUNT(DISTINCT s.session_id) as total_sessions,
        COUNT(m.message_id) as total_messages,
        COUNT(DISTINCT m.session_id) as sessions_avec_messages,
        AVG(s.satisfaction_score) as satisfaction_moyenne,
        COUNT(CASE WHEN s.statut = 'transférée' THEN 1 END) as escalades
    FROM sessions_conversation s
    LEFT JOIN messages m ON s.session_id = m.session_id
    WHERE s.date_debut >= %s AND s.date_debut <= %s
    """
    overview = db_config.execute_query(query_overview, [date_debut, date_fin])[0]
    
    print("\n📈 VUE D'ENSEMBLE")
    print("-" * 60)
    print(f"Sessions totales: {overview['total_sessions']}")
    print(f"Messages totaux: {overview['total_messages']}")
    print(f"Sessions actives: {overview['sessions_avec_messages']}")
    if overview['satisfaction_moyenne']:
        print(f"Satisfaction moyenne: {overview['satisfaction_moyenne']:.2f}/5")
    print(f"Escalades vers conseillers: {overview['escalades']}")
    
    # 2. Intentions les plus utilisées
    query_intents = """
    SELECT 
        intention_detectee,
        COUNT(*) as utilisations,
        AVG(confiance_score) as confiance_moyenne
    FROM messages
    WHERE timestamp >= %s AND timestamp <= %s
    AND intention_detectee IS NOT NULL
    GROUP BY intention_detectee
    ORDER BY utilisations DESC
    LIMIT 10
    """
    intents = db_config.execute_query(query_intents, [date_debut, date_fin])
    
    print("\n🎯 TOP 10 INTENTIONS")
    print("-" * 60)
    for intent in intents:
        print(f"{intent['intention_detectee']:30} | "
              f"{intent['utilisations']:4} utilisations | "
              f"Confiance: {intent['confiance_moyenne']:.2%}")
    
    # 3. Performance du chatbot
    query_performance = """
    SELECT 
        DATE(timestamp) as date,
        COUNT(*) as messages,
        AVG(temps_reponse_ms) as temps_reponse_moyen,
        COUNT(CASE WHEN intention_detectee IS NULL 
              AND expediteur = 'user' THEN 1 END) as echecs
    FROM messages
    WHERE timestamp >= %s AND timestamp <= %s
    GROUP BY DATE(timestamp)
    ORDER BY date
    """
    performance = db_config.execute_query(query_performance, [date_debut, date_fin])
    
    print("\n⚡ PERFORMANCE QUOTIDIENNE")
    print("-" * 60)
    print(f"{'Date':12} | {'Messages':8} | {'Temps (ms)':10} | {'Échecs':6}")
    print("-" * 60)
    for perf in performance:
        temps = perf['temps_reponse_moyen'] if perf['temps_reponse_moyen'] else 0
        print(f"{perf['date']} | {perf['messages']:8} | "
              f"{temps:10.0f} | {perf['echecs']:6}")
    
    # 4. Alertes de fraude
    query_fraud = """
    SELECT 
        COUNT(*) as total_alertes,
        COUNT(CASE WHEN statut = 'nouvelle' THEN 1 END) as nouvelles,
        COUNT(CASE WHEN statut = 'validée' THEN 1 END) as confirmees,
        COUNT(CASE WHEN statut = 'fausse_alerte' THEN 1 END) as fausses_alertes,
        AVG(score_fraude) as score_moyen
    FROM alertes_fraude
    WHERE date_alerte >= %s AND date_alerte <= %s
    """
    fraud = db_config.execute_query(query_fraud, [date_debut, date_fin])[0]
    
    print("\n⚠️  DÉTECTION DE FRAUDE")
    print("-" * 60)
    print(f"Alertes totales: {fraud['total_alertes']}")
    print(f"Nouvelles alertes: {fraud['nouvelles']}")
    print(f"Fraudes confirmées: {fraud['confirmees']}")
    print(f"Fausses alertes: {fraud['fausses_alertes']}")
    if fraud['score_moyen']:
        print(f"Score moyen: {fraud['score_moyen']:.2f}")
    
    # 5. Problèmes à résoudre
    query_issues = """
    SELECT 
        m.contenu,
        COUNT(*) as frequence
    FROM messages m
    WHERE m.timestamp >= %s AND m.timestamp <= %s
    AND m.intention_detectee IS NULL
    AND m.expediteur = 'user'
    GROUP BY m.contenu
    ORDER BY frequence DESC
    LIMIT 10
    """
    issues = db_config.execute_query(query_issues, [date_debut, date_fin])
    
    if issues and len(issues) > 0:
        print("\n❓ MESSAGES NON COMPRIS (Top 10)")
        print("-" * 60)
        for issue in issues:
            print(f"[{issue['frequence']:2}x] {issue['contenu'][:50]}...")
    
    print("\n" + "=" * 60)
    print(f"Rapport généré le {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

if __name__ == '__main__':
    import sys
    
    days = 7
    if len(sys.argv) > 1:
        days = int(sys.argv[1])
    
    generate_report(days)