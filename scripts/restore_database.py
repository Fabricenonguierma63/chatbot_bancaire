# scripts/restore_database.py
"""Script pour restaurer la base de données depuis le dump"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))


import os
import sys
import subprocess
from dotenv import load_dotenv

load_dotenv()

def restore_database():
    """Restaurer la base de données depuis le fichier dump.sql"""
    
    db_host = os.getenv('DB_HOST', 'localhost')
    db_port = os.getenv('DB_PORT', '5432')
    db_name = os.getenv('DB_NAME', 'chatbot_bancaire')
    db_user = os.getenv('DB_USER', 'postgres')
    
    dump_file = 'scripts/dump.sql'
    
    if not os.path.exists(dump_file):
        print(f"❌ Fichier {dump_file} introuvable")
        return False
    
    print(f"📥 Restauration de la base de données {db_name}...")
    
    try:
        # Commande psql pour restaurer
        cmd = [
            'psql',
            '-h', db_host,
            '-p', db_port,
            '-U', db_user,
            '-d', db_name,
            '-f', dump_file
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            env={**os.environ, 'PGPASSWORD': os.getenv('DB_PASSWORD', '')}
        )
        
        if result.returncode == 0:
            print("✅ Base de données restaurée avec succès!")
            return True
        else:
            print(f"❌ Erreur lors de la restauration:")
            print(result.stderr)
            return False
            
    except FileNotFoundError:
        print("❌ psql n'est pas installé ou n'est pas dans le PATH")
        return False
    except Exception as e:
        print(f"❌ Erreur: {str(e)}")
        return False

if __name__ == '__main__':
    restore_database()