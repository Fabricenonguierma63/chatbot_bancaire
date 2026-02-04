# -*- coding: utf-8 -*-
"""
Test simple de connexion PostgreSQL
Fichier: scripts/test_connection.py
"""

import psycopg2
from pathlib import Path

def load_env():
    """Charger le .env"""
    env_path = Path(__file__).parent.parent / '.env'
    env_vars = {}
    
    if env_path.exists():
        with open(env_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    value = value.strip().strip('"').strip("'")
                    env_vars[key.strip()] = value
    return env_vars

ENV = load_env()

print("=" * 60)
print("🔍 TEST DE CONNEXION POSTGRESQL")
print("=" * 60)

# Afficher la configuration (sans le mot de passe)
print("\n📋 Configuration détectée:")
print(f"   HOST: {ENV.get('DB_HOST', 'localhost')}")
print(f"   PORT: {ENV.get('DB_PORT', '5436')}")
print(f"   DATABASE: {ENV.get('DB_NAME', 'chatbot_bancaire')}")
print(f"   USER: {ENV.get('DB_USER', 'postgres')}")
print(f"   PASSWORD: {'*' * len(ENV.get('DB_PASSWORD', ''))}")

# Test de connexion simple
try:
    print("\n🔌 Tentative de connexion...")
    
    conn = psycopg2.connect(
        host=ENV.get('DB_HOST', 'localhost'),
        port=int(ENV.get('DB_PORT', 5436)),
        database=ENV.get('DB_NAME', 'chatbot_bancaire'),
        user=ENV.get('DB_USER', 'postgres'),
        password=ENV.get('DB_PASSWORD', ''),
        connect_timeout=5,
        client_encoding='UTF8'
    )
    
    cursor = conn.cursor()
    
    # Test 1: Version PostgreSQL
    cursor.execute("SELECT version();")
    version = cursor.fetchone()[0]
    print(f"✅ Connexion réussie !")
    print(f"\n📊 Informations serveur:")
    print(f"   PostgreSQL: {version.split(',')[0]}")
    
    # Test 2: Liste des bases de données
    cursor.execute("SELECT datname FROM pg_database WHERE datistemplate = false;")
    databases = cursor.fetchall()
    print(f"\n💾 Bases de données disponibles:")
    for db in databases:
        print(f"   • {db[0]}")
    
    # Test 3: Liste des tables dans chatbot_bancaire
    cursor.execute("""
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_schema = 'public'
        ORDER BY table_name;
    """)
    tables = cursor.fetchall()
    
    print(f"\n📁 Tables dans '{ENV.get('DB_NAME', 'chatbot_bancaire')}':")
    if tables:
        for table in tables:
            print(f"   • {table[0]}")
    else:
        print("   ⚠️ Aucune table trouvée (base vide)")
    
    cursor.close()
    conn.close()
    
    print("\n" + "=" * 60)
    print("✅ TEST TERMINÉ AVEC SUCCÈS")
    print("=" * 60)
    
except psycopg2.OperationalError as e:
    print(f"\n❌ ERREUR DE CONNEXION:")
    print(f"   {str(e)}")
    print(f"\n💡 Solutions possibles:")
    print(f"   1. Vérifiez que PostgreSQL est démarré")
    print(f"   2. Vérifiez le port (actuellement: {ENV.get('DB_PORT', '5436')})")
    print(f"   3. Vérifiez le mot de passe dans le fichier .env")
    print(f"   4. Vérifiez que la base '{ENV.get('DB_NAME', 'chatbot_bancaire')}' existe")
    
except UnicodeDecodeError as e:
    print(f"\n❌ ERREUR D'ENCODAGE:")
    print(f"   {str(e)}")
    print(f"\n💡 Solution:")
    print(f"   Votre fichier .env contient des caractères spéciaux mal encodés")
    print(f"   Réenregistrez-le en UTF-8 sans BOM")
    
except Exception as e:
    print(f"\n❌ ERREUR INATTENDUE:")
    print(f"   Type: {type(e).__name__}")
    print(f"   Message: {str(e)}")

print()