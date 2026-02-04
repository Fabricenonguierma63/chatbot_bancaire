#!/usr/bin/env python3
# scripts/create_admin.py - Script de création d'un compte administrateur

import sys
import os
from pathlib import Path

# Ajouter le répertoire parent au PYTHONPATH
sys.path.insert(0, str(Path(__file__).parent.parent))

from werkzeug.security import generate_password_hash
from config.database import db_config
import getpass

def create_admin():
    """Créer un compte administrateur interactivement"""
    
    print("\n" + "="*60)
    print("🔐 CRÉATION D'UN COMPTE ADMINISTRATEUR")
    print("="*60 + "\n")
    
    # Demander les informations
    print("📋 Informations du compte administrateur:\n")
    
    username = input("Nom d'utilisateur (ex: admin): ").strip()
    if not username:
        print("❌ Le nom d'utilisateur est requis")
        return
    
    email = input("Email: ").strip()
    if not email or '@' not in email:
        print("❌ Email invalide")
        return
    
    nom = input("Nom: ").strip()
    prenom = input("Prénom: ").strip()
    
    # Demander le mot de passe avec confirmation
    while True:
        password = getpass.getpass("Mot de passe (min 8 caractères): ")
        if len(password) < 8:
            print("❌ Le mot de passe doit contenir au moins 8 caractères")
            continue
        
        password_confirm = getpass.getpass("Confirmer le mot de passe: ")
        if password != password_confirm:
            print("❌ Les mots de passe ne correspondent pas")
            continue
        break
    
    # Choisir le rôle
    print("\n📊 Rôles disponibles:")
    print("  1. super_admin (accès complet)")
    print("  2. admin (accès standard)")
    print("  3. viewer (lecture seule)")
    
    role_choice = input("\nChoisir un rôle (1-3, défaut: 2): ").strip() or "2"
    roles_map = {
        "1": "super_admin",
        "2": "admin",
        "3": "viewer"
    }
    role = roles_map.get(role_choice, "admin")
    
    print(f"\n📝 Récapitulatif:")
    print(f"  • Username: {username}")
    print(f"  • Email: {email}")
    print(f"  • Nom: {nom} {prenom}")
    print(f"  • Rôle: {role}")
    
    confirm = input("\n✅ Confirmer la création ? (o/N): ").strip().lower()
    if confirm != 'o':
        print("❌ Création annulée")
        return
    
    try:
        # Vérifier si l'utilisateur existe déjà
        check_query = """
            SELECT user_id FROM admin_users 
            WHERE username = %s OR email = %s
        """
        existing = db_config.execute_query(check_query, [username, email])
        
        if existing:
            print(f"\n❌ ERREUR: Un administrateur existe déjà avec ce username ou email")
            return
        
        # Hasher le mot de passe
        password_hash = generate_password_hash(password)
        
        # Créer l'administrateur
        insert_query = """
            INSERT INTO admin_users (
                username, 
                email, 
                nom, 
                prenom, 
                password_hash, 
                role, 
                is_active
            )
            VALUES (%s, %s, %s, %s, %s, %s, TRUE)
            RETURNING user_id, username, email, role
        """
        
        result = db_config.execute_query(
            insert_query, 
            [username, email, nom, prenom, password_hash, role]
        )
        
        if result:
            admin = result[0]
            print("\n" + "="*60)
            print("✅ ADMINISTRATEUR CRÉÉ AVEC SUCCÈS")
            print("="*60)
            print(f"\n📋 Détails du compte:")
            print(f"  • ID: {admin['user_id']}")
            print(f"  • Username: {admin['username']}")
            print(f"  • Email: {admin['email']}")
            print(f"  • Rôle: {admin['role']}")
            print(f"\n🔐 Connexion:")
            print(f"  • URL: http://127.0.0.1:5000/auth/admin/login")
            print(f"  • Username: {admin['username']}")
            print(f"  • Password: [le mot de passe que vous avez saisi]")
            print("\n" + "="*60 + "\n")
        else:
            print("\n❌ Erreur lors de la création de l'administrateur")
            
    except Exception as e:
        print(f"\n❌ ERREUR: {str(e)}")
        import traceback
        traceback.print_exc()

def list_admins():
    """Lister tous les administrateurs"""
    try:
        query = """
            SELECT 
                user_id,
                username,
                email,
                nom,
                prenom,
                role,
                is_active,
                date_creation,
                derniere_connexion
            FROM admin_users
            ORDER BY date_creation DESC
        """
        
        admins = db_config.execute_query(query)
        
        if not admins:
            print("\n📋 Aucun administrateur trouvé\n")
            return
        
        print("\n" + "="*100)
        print("📋 LISTE DES ADMINISTRATEURS")
        print("="*100 + "\n")
        
        for admin in admins:
            status = "🟢 Actif" if admin['is_active'] else "🔴 Inactif"
            last_login = admin['derniere_connexion'].strftime('%d/%m/%Y %H:%M') if admin['derniere_connexion'] else "Jamais"
            
            print(f"ID: {admin['user_id']} | {status}")
            print(f"  • Username: {admin['username']}")
            print(f"  • Email: {admin['email']}")
            print(f"  • Nom: {admin['prenom']} {admin['nom']}")
            print(f"  • Rôle: {admin['role']}")
            print(f"  • Créé le: {admin['date_creation'].strftime('%d/%m/%Y %H:%M')}")
            print(f"  • Dernière connexion: {last_login}")
            print("-" * 100)
        
        print(f"\n📊 Total: {len(admins)} administrateur(s)\n")
        
    except Exception as e:
        print(f"\n❌ ERREUR: {str(e)}")

def delete_admin():
    """Supprimer un administrateur"""
    try:
        # Lister d'abord
        list_admins()
        
        user_id = input("\n🗑️  ID de l'administrateur à supprimer (ou 'q' pour annuler): ").strip()
        if user_id.lower() == 'q':
            return
        
        try:
            user_id = int(user_id)
        except ValueError:
            print("❌ ID invalide")
            return
        
        # Vérifier que l'admin existe
        check_query = "SELECT username, email FROM admin_users WHERE user_id = %s"
        admin = db_config.execute_query(check_query, [user_id])
        
        if not admin:
            print(f"❌ Aucun administrateur trouvé avec l'ID {user_id}")
            return
        
        admin = admin[0]
        print(f"\n⚠️  Vous allez supprimer: {admin['username']} ({admin['email']})")
        confirm = input("Confirmer la suppression ? (o/N): ").strip().lower()
        
        if confirm != 'o':
            print("❌ Suppression annulée")
            return
        
        # Supprimer
        delete_query = "DELETE FROM admin_users WHERE user_id = %s"
        db_config.execute_query(delete_query, [user_id], fetch=False)
        
        print(f"✅ Administrateur supprimé avec succès")
        
    except Exception as e:
        print(f"\n❌ ERREUR: {str(e)}")

def main():
    """Menu principal"""
    while True:
        print("\n" + "="*60)
        print("🔐 GESTION DES ADMINISTRATEURS")
        print("="*60)
        print("\n1. Créer un nouvel administrateur")
        print("2. Lister les administrateurs")
        print("3. Supprimer un administrateur")
        print("4. Quitter")
        
        choice = input("\nChoisir une option (1-4): ").strip()
        
        if choice == '1':
            create_admin()
        elif choice == '2':
            list_admins()
        elif choice == '3':
            delete_admin()
        elif choice == '4':
            print("\n👋 Au revoir!\n")
            break
        else:
            print("❌ Option invalide")

if __name__ == '__main__':
    try:
        # Tester la connexion DB
        db_config.test_connection()
        print("✅ Connexion à la base de données établie\n")
        
        # Vérifier que la table admin_users existe
        check_table = """
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = 'admin_users'
            )
        """
        result = db_config.execute_query(check_table)
        
        if not result or not result[0]['exists']:
            print("❌ ERREUR: La table 'admin_users' n'existe pas")
            print("👉 Exécutez d'abord: python scripts/init_auth_system.py")
            sys.exit(1)
        
        main()
        
    except KeyboardInterrupt:
        print("\n\n👋 Interruption par l'utilisateur. Au revoir!\n")
    except Exception as e:
        print(f"\n❌ ERREUR FATALE: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)