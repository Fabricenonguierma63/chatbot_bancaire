#!/usr/bin/env python3
"""
Script pour réinitialiser le mot de passe d'un administrateur
Usage: python reset_admin_password.py
"""

import sys
import os
from werkzeug.security import generate_password_hash

# Ajouter le répertoire parent au path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from config.database import db_config

def reset_admin_password(username, new_password):
    """Réinitialiser le mot de passe d'un admin"""
    try:
        # Hasher le nouveau mot de passe
        password_hash = generate_password_hash(new_password)
        
        # Mettre à jour dans la base
        query = """
        UPDATE admin_users
        SET password_hash = %s,
            date_modification = CURRENT_TIMESTAMP
        WHERE username = %s OR email = %s
        RETURNING user_id, username, email, role
        """
        
        result = db_config.execute_query(
            query, 
            [password_hash, username, username],
            fetch=True
        )
        
        if result:
            admin = result[0]
            print(f"\n✅ Mot de passe réinitialisé avec succès !")
            print(f"📋 Détails du compte:")
            print(f"   - ID: {admin['user_id']}")
            print(f"   - Username: {admin['username']}")
            print(f"   - Email: {admin['email']}")
            print(f"   - Rôle: {admin['role']}")
            print(f"\n🔐 Nouveau mot de passe: {new_password}")
            print(f"\n⚠️  Changez ce mot de passe après la première connexion !")
            return True
        else:
            print(f"\n❌ Aucun administrateur trouvé avec l'identifiant: {username}")
            return False
            
    except Exception as e:
        print(f"\n❌ Erreur: {str(e)}")
        return False

def create_admin(username, email, password, nom="Admin", prenom="Système", role="admin"):
    """Créer un nouveau compte administrateur"""
    try:
        password_hash = generate_password_hash(password)
        
        query = """
        INSERT INTO admin_users (username, email, password_hash, nom, prenom, role, is_active)
        VALUES (%s, %s, %s, %s, %s, %s, TRUE)
        RETURNING user_id, username, email, role
        """
        
        result = db_config.execute_query(
            query,
            [username, email, password_hash, nom, prenom, role],
            fetch=True
        )
        
        if result:
            admin = result[0]
            print(f"\n✅ Administrateur créé avec succès !")
            print(f"📋 Détails du compte:")
            print(f"   - ID: {admin['user_id']}")
            print(f"   - Username: {admin['username']}")
            print(f"   - Email: {admin['email']}")
            print(f"   - Rôle: {admin['role']}")
            print(f"\n🔐 Mot de passe: {password}")
            return True
        else:
            print(f"\n❌ Échec de la création de l'administrateur")
            return False
            
    except Exception as e:
        print(f"\n❌ Erreur: {str(e)}")
        if "unique" in str(e).lower():
            print("💡 Cet username ou email existe déjà")
        return False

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
        ORDER BY user_id
        """
        
        admins = db_config.execute_query(query)
        
        if admins:
            print(f"\n📋 Liste des administrateurs ({len(admins)}):")
            print("\n" + "="*100)
            for admin in admins:
                status = "✅ Actif" if admin['is_active'] else "❌ Inactif"
                last_login = admin['derniere_connexion'].strftime('%Y-%m-%d %H:%M') if admin['derniere_connexion'] else "Jamais"
                
                print(f"ID: {admin['user_id']}")
                print(f"  Username: {admin['username']}")
                print(f"  Email: {admin['email']}")
                print(f"  Nom: {admin.get('nom', 'N/A')} {admin.get('prenom', 'N/A')}")
                print(f"  Rôle: {admin['role']}")
                print(f"  Statut: {status}")
                print(f"  Créé le: {admin['date_creation'].strftime('%Y-%m-%d %H:%M')}")
                print(f"  Dernière connexion: {last_login}")
                print("-"*100)
        else:
            print("\n⚠️  Aucun administrateur trouvé dans la base")
            
    except Exception as e:
        print(f"\n❌ Erreur: {str(e)}")

def main():
    """Menu principal"""
    print("\n" + "="*100)
    print("🔐 GESTION DES ADMINISTRATEURS - CHATBOT BANCAIRE")
    print("="*100)
    
    while True:
        print("\n📋 Menu:")
        print("  1. Lister tous les administrateurs")
        print("  2. Réinitialiser le mot de passe d'un admin")
        print("  3. Créer un nouveau compte admin")
        print("  4. Quitter")
        
        choix = input("\n👉 Votre choix: ").strip()
        
        if choix == "1":
            list_admins()
            
        elif choix == "2":
            print("\n🔄 RÉINITIALISATION DE MOT DE PASSE")
            username = input("Username ou email de l'admin: ").strip()
            if not username:
                print("❌ Username requis")
                continue
                
            new_password = input("Nouveau mot de passe (min 8 caractères): ").strip()
            if len(new_password) < 8:
                print("❌ Le mot de passe doit contenir au moins 8 caractères")
                continue
                
            confirm = input(f"Confirmer la réinitialisation pour '{username}' ? (o/n): ").strip().lower()
            if confirm == 'o':
                reset_admin_password(username, new_password)
                
        elif choix == "3":
            print("\n➕ CRÉATION D'UN NOUVEAU COMPTE ADMIN")
            username = input("Username: ").strip()
            email = input("Email: ").strip()
            nom = input("Nom: ").strip()
            prenom = input("Prénom: ").strip()
            password = input("Mot de passe (min 8 caractères): ").strip()
            
            if not all([username, email, password]):
                print("❌ Tous les champs sont requis")
                continue
                
            if len(password) < 8:
                print("❌ Le mot de passe doit contenir au moins 8 caractères")
                continue
            
            print("\nRôles disponibles:")
            print("  1. admin (accès standard)")
            print("  2. super_admin (accès complet)")
            role_choice = input("Choisir le rôle (1 ou 2): ").strip()
            role = "super_admin" if role_choice == "2" else "admin"
            
            confirm = input(f"\nCréer '{username}' avec le rôle '{role}' ? (o/n): ").strip().lower()
            if confirm == 'o':
                create_admin(username, email, password, nom, prenom, role)
                
        elif choix == "4":
            print("\n👋 Au revoir !")
            break
            
        else:
            print("❌ Choix invalide")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Programme interrompu par l'utilisateur")
    except Exception as e:
        print(f"\n❌ Erreur fatale: {str(e)}")
        import traceback
        traceback.print_exc()