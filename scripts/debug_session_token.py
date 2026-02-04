"""Déboguer le problème de session"""
import sys
import os

# Ajouter le répertoire parent au path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from models.database_models import Session
from config.database import db_config

print("\n" + "="*80)
print("🔍 DIAGNOSTIC DES SESSIONS")
print("="*80 + "\n")

# 1. Créer une session
print("1️⃣  Création d'une session...")
token = Session.create(None, '127.0.0.1', 'Test')
print(f"   Token retourné: {token}")
print(f"   Type: {type(token)}\n")

# 2. Vérifier dans la base
print("2️⃣  Vérification dans la base de données...")
query = """
SELECT session_id, session_token, statut, date_debut
FROM sessions_conversation
ORDER BY date_debut DESC
LIMIT 5
"""
sessions = db_config.execute_query(query)

print("   Sessions récentes:")
for s in sessions:
    print(f"      • ID {s['session_id']}: token={s['session_token'][:30]}... statut={s['statut']}")

# 3. Essayer de récupérer par token
if token:
    print(f"\n3️⃣  Récupération de la session avec le token...")
    session = Session.get_by_token(token)
    
    if session:
        print(f"   ✅ Session trouvée!")
        print(f"      • session_id: {session['session_id']}")
        print(f"      • client_id: {session.get('client_id')}")
        print(f"      • statut: {session.get('statut')}")
    else:
        print(f"   ❌ Session NON trouvée avec le token!")
        print(f"   💡 Le token retourné ne correspond pas à ce qui est en base")

# 4. Vérifier la fonction SQL
print(f"\n4️⃣  Test direct de la fonction SQL...")
result = db_config.call_function('creer_session', [None, '127.0.0.1', 'Direct Test'], commit=True)
print(f"   Résultat SQL: {result}")
if result:
    print(f"   Clés retournées: {list(result[0].keys())}")
    print(f"   Valeurs: {result[0]}")

print("\n" + "="*80 + "\n")