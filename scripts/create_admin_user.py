# scripts/create_admin_user.py
"""Script pour créer un utilisateur administrateur"""
from config.database import db_config
import hashlib
import getpass
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

def hash_password(password):
    """Hasher un mot de passe"""
    return hashlib.sha256(password.encode()).hexdigest()

def create_admin():
    print("=== Création d'un utilisateur administrateur ===\n")
    
    # Demander les informations
    nom = input("Nom: ")
    prenom = input("Prénom: ")
    email = input("Email: ")
    telephone = input("Téléphone: ")
    
    # Mot de passe
    while True:
        password = getpass.getpass("Mot de passe: ")
        password_confirm = getpass.getpass("Confirmer le mot de passe: ")
        
        if password == password_confirm:
            if len(password) < 8:
                print("⚠️  Le mot de passe doit contenir au moins 8 caractères")
                continue
            break
        else:
            print("⚠️  Les mots de passe ne correspondent pas")
    
    # Hasher le mot de passe
    password_hash = hash_password(password)
    
    try:
        # Créer le client avec rôle admin
        query = """
        INSERT INTO clients (nom, prenom, email, telephone, role, password_hash)
        VALUES (%s, %s, %s, %s, 'admin', %s)
        RETURNING client_id
        """
        result = db_config.execute_query(
            query, 
            [nom, prenom, email, telephone, password_hash]
        )
        
        if result:
            print(f"\n✅ Administrateur créé avec succès!")
            print(f"   ID: {result[0]['client_id']}")
            print(f"   Email: {email}")
        
    except Exception as e:
        print(f"\n❌ Erreur: {str(e)}")

if __name__ == '__main__':
    create_admin()