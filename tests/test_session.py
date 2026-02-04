"""Test simple de création de session"""
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from models.database_models import Session
from config.database import db_config

print("\n" + "="*80)
print("🧪 TEST DE CRÉATION DE SESSION")
print("="*80 + "\n")

# Test de la fonction SQL directement
print("1️⃣  Test de la fonction SQL creer_session()...")
try:
    result = db_config.call_function('creer_session', [None, '127.0.0.1', 'Test'], commit=True)
    print(f"   ✅ Résultat: {result}")
    
    if result:
        print(f"   📋 Type: {type(result)}")
        print(f"   📋 Contenu: {result[0]}")
        print(f"   📋 Clés: {list(result[0].keys())}")
except Exception as e:
    print(f"   ❌ Erreur: {str(e)}")
    import traceback
    traceback.print_exc()

print()

# Test de Session.create()
print("2️⃣  Test de Session.create()...")
try:
    session_token = Session.create(None, '127.0.0.1', 'Test2')
    print(f"   ✅ Session token: {session_token}")
    print(f"   📋 Type: {type(session_token)}")
    
    if session_token:
        print(f"   ✅ Token reçu: {session_token[:30] if len(str(session_token)) > 30 else session_token}...")
    else:
        print(f"   ❌ Token est None!")
except Exception as e:
    print(f"   ❌ Erreur: {str(e)}")
    import traceback
    traceback.print_exc()

print("\n" + "="*80 + "\n")