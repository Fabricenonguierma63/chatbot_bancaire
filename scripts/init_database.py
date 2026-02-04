# scripts/init_database.py
"""Script d'initialisation de la base de données"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))


import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
import os
import sys
import subprocess
from dotenv import load_dotenv

load_dotenv()

def create_database():
    """Créer la base de données si elle n'existe pas"""
    
    print("🗄️  Vérification de la base de données...")
    
    # Connexion au serveur PostgreSQL (base postgres par défaut)
    try:
        conn = psycopg2.connect(
            host=os.getenv('DB_HOST', 'localhost'),
            port=os.getenv('DB_PORT', 5432),
            user=os.getenv('DB_USER', 'postgres'),
            password=os.getenv('DB_PASSWORD'),
            database='postgres'
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()
        
        db_name = os.getenv('DB_NAME', 'chatbot_bancaire')
        
        # Vérifier si la base existe
        cursor.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s",
            (db_name,)
        )
        
        if cursor.fetchone():
            print(f"ℹ️  La base de données '{db_name}' existe déjà")
            
            # Demander confirmation pour supprimer
            response = input(f"Voulez-vous supprimer et recréer '{db_name}' ? (oui/non): ")
            if response.lower() == 'oui':
                # Fermer les connexions actives
                cursor.execute(f"""
                    SELECT pg_terminate_backend(pg_stat_activity.pid)
                    FROM pg_stat_activity
                    WHERE pg_stat_activity.datname = '{db_name}'
                    AND pid <> pg_backend_pid()
                """)
                
                # Supprimer la base
                cursor.execute(f"DROP DATABASE {db_name}")
                print(f"🗑️  Base de données '{db_name}' supprimée")
                
                # Recréer
                cursor.execute(f"CREATE DATABASE {db_name}")
                print(f"✅ Base de données '{db_name}' créée")
            else:
                print("ℹ️  Conservation de la base existante")
        else:
            # Créer la base
            cursor.execute(f"CREATE DATABASE {db_name}")
            print(f"✅ Base de données '{db_name}' créée avec succès")
        
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ Erreur: {str(e)}")
        return False

def restore_schema():
    """Restaurer le schéma depuis le dump"""
    
    print("\n📥 Restauration du schéma de la base de données...")
    
    db_host = os.getenv('DB_HOST', 'localhost')
    db_port = os.getenv('DB_PORT', '5432')
    db_name = os.getenv('DB_NAME', 'chatbot_bancaire')
    db_user = os.getenv('DB_USER', 'postgres')
    db_password = os.getenv('DB_PASSWORD', '')
    
    dump_file = 'scripts/dump.sql'
    
    if not os.path.exists(dump_file):
        print(f"❌ Fichier {dump_file} introuvable")
        return False
    
    try:
        # Utiliser psql pour restaurer
        cmd = [
            'psql',
            '-h', db_host,
            '-p', str(db_port),
            '-U', db_user,
            '-d', db_name,
            '-f', dump_file,
            '-q'  # Mode silencieux
        ]
        
        env = os.environ.copy()
        env['PGPASSWORD'] = db_password
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            env=env
        )
        
        if result.returncode == 0:
            print("✅ Schéma restauré avec succès!")
            
            # Afficher les statistiques
            conn = psycopg2.connect(
                host=db_host,
                port=db_port,
                database=db_name,
                user=db_user,
                password=db_password
            )
            cursor = conn.cursor()
            
            # Compter les tables
            cursor.execute("""
                SELECT COUNT(*) FROM information_schema.tables 
                WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
            """)
            nb_tables = cursor.fetchone()[0]
            
            # Compter les fonctions
            cursor.execute("""
                SELECT COUNT(*) FROM pg_proc p
                JOIN pg_namespace n ON p.pronamespace = n.oid
                WHERE n.nspname = 'public'
            """)
            nb_functions = cursor.fetchone()[0]
            
            print(f"\n📊 Statistiques:")
            print(f"   - Tables créées: {nb_tables}")
            print(f"   - Fonctions créées: {nb_functions}")
            
            cursor.close()
            conn.close()
            
            return True
        else:
            print(f"❌ Erreur lors de la restauration:")
            print(result.stderr)
            return False
            
    except FileNotFoundError:
        print("❌ psql n'est pas installé. Installez PostgreSQL client:")
        print("   - Ubuntu/Debian: sudo apt install postgresql-client")
        print("   - macOS: brew install postgresql")
        print("   - Windows: Téléchargez depuis postgresql.org")
        return False
    except Exception as e:
        print(f"❌ Erreur: {str(e)}")
        return False

if __name__ == '__main__':
    print("🚀 Initialisation de la base de données...\n")
    
    # Étape 1: Créer la base
    if not create_database():
        print("\n❌ Échec de la création de la base de données")
        exit(1)
    
    # Étape 2: Restaurer le schéma
    if not restore_schema():
        print("\n❌ Échec de la restauration du schéma")
        exit(1)
    
    print("\n✨ Initialisation terminée avec succès!")
    print("\n📝 Prochaines étapes:")
    print("   1. python scripts/seed_data.py      # Insérer des données de test")
    print("   2. python scripts/train_model.py    # Entraîner le modèle NLP")
    print("   3. python app.py                    # Lancer l'application")