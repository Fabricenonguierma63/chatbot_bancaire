#!/usr/bin/env python3
"""
Script simple pour créer un administrateur
Fonctionne depuis n'importe quel répertoire
"""

import sys
import os

# Changer le répertoire de travail vers la racine du projet
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(script_dir)
os.chdir(project_root)
sys.path.insert(0, project_root)

print(f"📂 Répertoire de travail: {os.getcwd()}")

try:
    from config.database import db_config
    from werkzeug.security import generate_password_hash
    print("✅ Modules importés avec succès")
except ImportError as e:
    print(f"❌ Erreur d'import: {e}")
    print(f"\n💡 Assurez-vous d'être dans le bon répertoire:")
    print(f"   cd {project_root}")
    print(f"   python scripts/create_admin_simple.py")
    sys.exit(1)

def create_admin(username, email, password, role='super_admin'):
    """Créer un administrateur"""
    try:
        print(f"\n🔧 Création de l'admin '{username}'...")
        
        # Vérifier si existe déjà
        check_query = """
            SELECT user_id FROM admin_users 
            WHERE email = %s OR username = %s
        """
        existing = db_config.execute_query(check_query, [email, username])
        
        if existing:
            print(f"⚠️  Un admin avec cet email/username existe déjà")
            print(f"   ID: {existing[0]['user_id']}")
            
            choice = input("\nRéinitialiser le mot de passe ? (oui/non): ").strip().lower()
            if choice in ['oui', 'o', 'yes', 'y']:
                password_hash = generate_password_hash(password)
                update_query = """
                    UPDATE admin_users 
                    SET password_hash = %s 
                    WHERE email = %s OR username = %s
                    RETURNING user_id, username, email, role
                """
                result = db_config.execute_query(
                    update_query,
                    [password_hash, email, username],
                    commit=True
                )
                
                if result:
                    print(f"\n✅ Mot de passe mis à jour!")
                    print(f"   Username: {result[0]['username']}")
                    print(f"   Email: {result[0]['email']}")
                    print(f"   Password: {password}")
                    return True
            
            return False
        
        # Créer le nouvel admin
        password_hash = generate_password_hash(password)
        
        insert_query = """
            INSERT INTO admin_users (username, email, password_hash, role, is_active)
            VALUES (%s, %s, %s, %s, TRUE)
            RETURNING user_id, username, email, role
        """
        
        result = db_config.execute_query(
            insert_query,
            [username, email.lower(), password_hash, role],
            commit=True
        )
        
        if result:
            admin = result[0]
            print(f"\n✅ Administrateur créé avec succès!")
            print(f"\n📋 Informations:")
            print(f"   ID: {admin['user_id']}")
            print(f"   Username: {admin['username']}")
            print(f"   Email: {admin['email']}")
            print(f"   Role: {admin['role']}")
            print(f"   Password: {password}")
            print(f"\n🔐 Gardez ces informations en sécurité!")
            return True
        
        return False
        
    except Exception as e:
        print(f"\n❌ Erreur: {e}")
        import traceback
        traceback.print_exc()
        return False

def list_admins():
    """Lister tous les admins"""
    try:
        query = """
            SELECT user_id, username, email, role, is_active,
                   date_creation, derniere_connexion
            FROM admin_users
            ORDER BY user_id
        """
        
        admins = db_config.execute_query(query)
        
        if not admins:
            print("\n📋 Aucun administrateur dans la base")
            return
        
        print(f"\n📋 Administrateurs ({len(admins)}):")
        print("=" * 80)
        
        for admin in admins:
            status = "🟢" if admin['is_active'] else "🔴"
            print(f"\n  {status} ID: {admin['user_id']}")
            print(f"     Username: {admin['username']}")
            print(f"     Email: {admin['email']}")
            print(f"     Role: {admin['role']}")
            print(f"     Créé le: {admin['date_creation']}")
            if admin['derniere_connexion']:
                print(f"     Dernière connexion: {admin['derniere_connexion']}")
        
        print("\n" + "=" * 80)
        
    except Exception as e:
        print(f"\n❌ Erreur: {e}")

def main():
    """Fonction principale"""
    print("\n" + "="*80)
    print("🔐 CRÉATION D'ADMINISTRATEUR")
    print("="*80)
    
    # Mode rapide
    if len(sys.argv) > 1 and sys.argv[1] == 'quick':
        print("\n🚀 Mode rapide - Création admin par défaut")
        success = create_admin('admin', 'admin@chatbot.local', 'admin123')
        return 0 if success else 1
    
    # Mode liste
    if len(sys.argv) > 1 and sys.argv[1] == 'list':
        list_admins()
        return 0
    
    # Mode interactif
    print("\n📝 Mode interactif")
    print("\nOptions:")
    print("  1. Créer un admin personnalisé")
    print("  2. Créer admin par défaut (admin/admin123)")
    print("  3. Lister les admins existants")
    print("  4. Quitter")
    
    choice = input("\nChoisir une option (1-4): ").strip()
    
    if choice == '1':
        print("\n📝 Informations du nouvel admin:")
        username = input("Username: ").strip()
        email = input("Email: ").strip()
        
        import getpass
        password = getpass.getpass("Password: ")
        password_confirm = getpass.getpass("Confirmer password: ")
        
        if password != password_confirm:
            print("❌ Les mots de passe ne correspondent pas")
            return 1
        
        success = create_admin(username, email, password)
        return 0 if success else 1
    
    elif choice == '2':
        success = create_admin('admin', 'admin@chatbot.local', 'admin123')
        return 0 if success else 1
    
    elif choice == '3':
        list_admins()
        return 0
    
    elif choice == '4':
        print("\n👋 Au revoir!")
        return 0
    
    else:
        print("❌ Choix invalide")
        return 1

if __name__ == '__main__':
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\n👋 Interruption...")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Erreur inattendue: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)