#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Script pour déboguer et corriger le mot de passe admin
"""

import psycopg2
from psycopg2.extras import RealDictCursor
from werkzeug.security import generate_password_hash, check_password_hash
import getpass
import os
from dotenv import load_dotenv

load_dotenv()

# Configuration DB
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'port': int(os.getenv('DB_PORT', 5436)),
    'database': os.getenv('DB_NAME', 'chatbot_bancaire'),
    'user': os.getenv('DB_USER', 'postgres'),
    'password': os.getenv('DB_PASSWORD', 'postgres')
}

def get_connection():
    """Connexion à la DB"""
    return psycopg2.connect(**DB_CONFIG)

def list_all_admins():
    """Lister tous les admins"""
    print("\n" + "="*60)
    print("📋 Liste des Administrateurs")
    print("="*60)
    
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT admin_id, username, nom, prenom, email, role, active, 
                       date_creation, LENGTH(password_hash) as hash_length
                FROM admins
                ORDER BY admin_id
            """)
            admins = cursor.fetchall()
            
            if not admins:
                print("\n⚠️  Aucun administrateur trouvé")
                return []
            
            for admin in admins:
                status = "✅ Actif" if admin['active'] else "❌ Inactif"
                print(f"\n{admin['admin_id']}. Username: {admin['username']}")
                print(f"   Nom: {admin['prenom']} {admin['nom']}")
                print(f"   Email: {admin['email']}")
                print(f"   Rôle: {admin['role']}")
                print(f"   Statut: {status}")
                print(f"   Hash length: {admin['hash_length']} caractères")
                print(f"   Créé le: {admin['date_creation']}")
            
            return admins
    finally:
        conn.close()

def test_password(username, password):
    """Tester un mot de passe"""
    print("\n" + "="*60)
    print(f"🧪 Test de Connexion pour: {username}")
    print("="*60)
    
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT username, password_hash
                FROM admins
                WHERE username = %s
            """, [username])
            
            admin = cursor.fetchone()
            
            if not admin:
                print(f"❌ Utilisateur '{username}' non trouvé")
                return False
            
            print(f"\n📊 Détails du hash:")
            print(f"   Longueur: {len(admin['password_hash'])} caractères")
            print(f"   Début: {admin['password_hash'][:50]}...")
            
            # Test de vérification
            is_valid = check_password_hash(admin['password_hash'], password)
            
            if is_valid:
                print(f"\n✅ Mot de passe CORRECT")
                return True
            else:
                print(f"\n❌ Mot de passe INCORRECT")
                return False
                
    finally:
        conn.close()

def reset_admin_password(username, new_password):
    """Réinitialiser le mot de passe d'un admin"""
    print("\n" + "="*60)
    print(f"🔄 Réinitialisation du mot de passe pour: {username}")
    print("="*60)
    
    # Générer le nouveau hash
    password_hash = generate_password_hash(new_password)
    
    print(f"\n📊 Nouveau hash généré:")
    print(f"   Longueur: {len(password_hash)} caractères")
    print(f"   Début: {password_hash[:50]}...")
    
    # Vérifier immédiatement le hash
    test_result = check_password_hash(password_hash, new_password)
    print(f"   Test immédiat: {'✅ OK' if test_result else '❌ ÉCHEC'}")
    
    if not test_result:
        print("\n❌ Le hash généré ne fonctionne pas correctement!")
        return False
    
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                UPDATE admins
                SET password_hash = %s
                WHERE username = %s
            """, [password_hash, username])
            
            rows_updated = cursor.rowcount
        
        conn.commit()
        
        if rows_updated > 0:
            print(f"\n✅ Mot de passe mis à jour avec succès")
            
            # Test final
            print("\n🧪 Test de vérification final...")
            if test_password(username, new_password):
                print("\n✅ Vérification réussie!")
                return True
            else:
                print("\n❌ La vérification a échoué")
                return False
        else:
            print(f"\n❌ Aucun utilisateur trouvé avec le username: {username}")
            return False
            
    except Exception as e:
        conn.rollback()
        print(f"\n❌ Erreur lors de la mise à jour: {str(e)}")
        return False
    finally:
        conn.close()

def main():
    """Menu principal"""
    print("\n" + "="*60)
    print("🔐 DEBUG & CORRECTION - Mots de passe Admin")
    print("="*60)
    
    while True:
        print("\n📋 Menu:")
        print("  1. Lister tous les administrateurs")
        print("  2. Tester un mot de passe")
        print("  3. Réinitialiser un mot de passe")
        print("  4. Créer un nouvel admin avec mot de passe simple")
        print("  0. Quitter")
        
        choice = input("\nChoisir une option (0-4) : ").strip()
        
        if choice == "0":
            print("\n👋 Au revoir!")
            break
            
        elif choice == "1":
            list_all_admins()
            
        elif choice == "2":
            admins = list_all_admins()
            if not admins:
                continue
                
            username = input("\nUsername à tester : ").strip()
            password = getpass.getpass("Mot de passe : ")
            test_password(username, password)
            
        elif choice == "3":
            admins = list_all_admins()
            if not admins:
                continue
                
            username = input("\nUsername à modifier : ").strip()
            
            print("\n⚠️  Nouveau mot de passe")
            new_password = getpass.getpass("Nouveau mot de passe (min 8 car.) : ")
            confirm = getpass.getpass("Confirmer : ")
            
            if new_password != confirm:
                print("❌ Les mots de passe ne correspondent pas")
                continue
                
            if len(new_password) < 8:
                print("❌ Le mot de passe doit contenir au moins 8 caractères")
                continue
            
            reset_admin_password(username, new_password)
            
        elif choice == "4":
            print("\n" + "="*60)
            print("👤 Créer un Admin avec Mot de Passe Simple")
            print("="*60)
            
            username = input("\nUsername : ").strip()
            nom = input("Nom : ").strip()
            prenom = input("Prénom : ").strip()
            email = input("Email : ").strip()
            
            # Mot de passe simple pour test
            print("\n⚠️  Pour faciliter les tests, utilisez un mot de passe simple")
            password = getpass.getpass("Mot de passe (min 8 car.) : ")
            confirm = getpass.getpass("Confirmer : ")
            
            if password != confirm:
                print("❌ Les mots de passe ne correspondent pas")
                continue
            
            if len(password) < 8:
                print("❌ Minimum 8 caractères")
                continue
            
            # Créer le hash
            password_hash = generate_password_hash(password)
            
            # Vérifier immédiatement
            if not check_password_hash(password_hash, password):
                print("❌ Le hash généré ne fonctionne pas!")
                continue
            
            conn = get_connection()
            try:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute("""
                        INSERT INTO admins (username, nom, prenom, email, password_hash, role, active)
                        VALUES (%s, %s, %s, %s, %s, 'admin', TRUE)
                        RETURNING admin_id, username
                    """, [username, nom, prenom, email, password_hash])
                    
                    result = cursor.fetchone()
                
                conn.commit()
                
                if result:
                    print(f"\n✅ Admin créé avec succès!")
                    print(f"   ID: {result['admin_id']}")
                    print(f"   Username: {result['username']}")
                    
                    # Test immédiat
                    print("\n🧪 Test de connexion immédiat...")
                    if test_password(username, password):
                        print("\n🎉 Tout fonctionne parfaitement!")
                        print(f"\n📋 Connectez-vous avec :")
                        print(f"   URL: http://localhost:5000/auth/admin/login")
                        print(f"   Username: {username}")
                        print(f"   Password: {password}")
                    
            except Exception as e:
                conn.rollback()
                print(f"❌ Erreur: {str(e)}")
            finally:
                conn.close()
        
        else:
            print("❌ Option invalide")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Opération annulée")
    except Exception as e:
        print(f"\n❌ Erreur: {str(e)}")
        import traceback
        traceback.print_exc()