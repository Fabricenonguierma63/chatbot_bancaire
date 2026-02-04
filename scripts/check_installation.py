# scripts/check_installation.py
"""Script de vérification de l'installation"""
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

def check_python_version():
    """Vérifier la version de Python"""
    print("🐍 Vérification de Python...")
    version = sys.version_info
    if version.major >= 3 and version.minor >= 8:
        print(f"   ✅ Python {version.major}.{version.minor}.{version.micro}")
        return True
    else:
        print(f"   ❌ Python {version.major}.{version.minor} (requis: 3.8+)")
        return False

def check_dependencies():
    """Vérifier les dépendances"""
    print("\n📦 Vérification des dépendances...")
    
    required = [
        ('flask', 'Flask'),
        ('psycopg2', 'PostgreSQL adapter'),
        ('numpy', 'NumPy'),
        ('dotenv', 'python-dotenv'),
    ]
    
    all_ok = True
    for module, name in required:
        try:
            __import__(module)
            print(f"   ✅ {name}")
        except ImportError:
            print(f"   ❌ {name} (non installé)")
            all_ok = False
    
    return all_ok

def check_database_connection():
    """Vérifier la connexion à la base de données"""
    print("\n🗄️  Vérification de PostgreSQL...")
    
    try:
        from dotenv import load_dotenv
        import psycopg2
        
        load_dotenv()
        
        conn = psycopg2.connect(
            host=os.getenv('DB_HOST', 'localhost'),
            port=os.getenv('DB_PORT', 5432),
            database=os.getenv('DB_NAME', 'chatbot_bancaire'),
            user=os.getenv('DB_USER', 'postgres'),
            password=os.getenv('DB_PASSWORD')
        )
        
        cursor = conn.cursor()
        cursor.execute("SELECT version()")
        version = cursor.fetchone()[0]
        print(f"   ✅ Connexion OK")
        print(f"   ℹ️  {version.split(',')[0]}")
        
        # Vérifier les tables
        cursor.execute("""
            SELECT COUNT(*) FROM information_schema.tables 
            WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
        """)
        nb_tables = cursor.fetchone()[0]
        print(f"   ℹ️  {nb_tables} tables trouvées")
        
        if nb_tables < 10:
            print(f"   ⚠️  Nombre de tables insuffisant (attendu: 15+)")
            print(f"   💡 Exécutez: python scripts/init_database.py")
            cursor.close()
            conn.close()
            return False
        
        cursor.close()
        conn.close()
        return True
        
    except ImportError:
        print("   ❌ psycopg2 non installé")
        return False
    except Exception as e:
        print(f"   ❌ Erreur de connexion: {str(e)}")
        print(f"   💡 Vérifiez vos paramètres dans .env")
        return False

def check_file_structure():
    """Vérifier la structure des fichiers"""
    print("\n📁 Vérification de la structure...")
    
    required_dirs = [
        'config', 'models', 'nlp', 'repositories',
        'routes', 'services', 'templates', 'static',
        'scripts', 'tests', 'data', 'logs'
    ]
    
    all_ok = True
    for directory in required_dirs:
        if os.path.isdir(directory):
            print(f"   ✅ {directory}/")
        else:
            print(f"   ❌ {directory}/ (manquant)")
            all_ok = False
    
    return all_ok

def check_env_file():
    """Vérifier le fichier .env"""
    print("\n⚙️  Vérification de la configuration...")
    
    if not os.path.exists('.env'):
        print("   ❌ Fichier .env manquant")
        print("   💡 Copiez .env.example vers .env")
        return False
    
    from dotenv import load_dotenv
    load_dotenv()
    
    required_vars = [
        'DB_HOST', 'DB_PORT', 'DB_NAME',
        'DB_USER', 'DB_PASSWORD', 'SECRET_KEY'
    ]
    
    all_ok = True
    for var in required_vars:
        value = os.getenv(var)
        if value:
            if var == 'DB_PASSWORD' or var == 'SECRET_KEY':
                print(f"   ✅ {var} = ****")
            else:
                print(f"   ✅ {var} = {value}")
        else:
            print(f"   ❌ {var} (non défini)")
            all_ok = False
    
    return all_ok

def check_nlp_data():
    """Vérifier les données NLP"""
    print("\n🤖 Vérification des données NLP...")
    
    intent_files = [
        'data/intents/salutations.json',
        'data/intents/transactions.json',
        'data/intents/support.json'
    ]
    
    all_ok = True
    for file in intent_files:
        if os.path.exists(file):
            print(f"   ✅ {file}")
        else:
            print(f"   ⚠️  {file} (manquant)")
            all_ok = False
    
    if not all_ok:
        print("   💡 Certains fichiers d'intentions sont manquants")
        print("   💡 Le modèle utilisera les données en base")
    
    return True  # Non bloquant

def main():
    """Fonction principale"""
    print("=" * 60)
    print("🔍 VÉRIFICATION DE L'INSTALLATION")
    print("=" * 60)
    
    checks = [
        ("Python", check_python_version),
        ("Dépendances", check_dependencies),
        ("Configuration", check_env_file),
        ("Structure", check_file_structure),
        ("Base de données", check_database_connection),
        ("Données NLP", check_nlp_data),
    ]
    
    results = []
    for name, check_func in checks:
        result = check_func()
        results.append((name, result))
    
    # Résumé
    print("\n" + "=" * 60)
    print("📊 RÉSUMÉ")
    print("=" * 60)
    
    all_critical_ok = True
    for name, result in results:
        status = "✅" if result else "❌"
        print(f"{status} {name}")
        if name in ["Python", "Dépendances", "Configuration", "Base de données"]:
            if not result:
                all_critical_ok = False
    
    print("=" * 60)
    
    if all_critical_ok:
        print("\n🎉 Installation vérifiée avec succès!")
        print("\n📝 Prochaines étapes:")
        print("   1. python scripts/seed_data.py")
        print("   2. python scripts/train_model.py")
        print("   3. python app.py")
        return 0
    else:
        print("\n⚠️  Certains éléments critiques sont manquants")
        print("📖 Consultez INSTALLATION.md pour l'aide")
        return 1

if __name__ == '__main__':
    exit_code = main()
    sys.exit(exit_code)