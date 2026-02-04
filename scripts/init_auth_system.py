#!/usr/bin/env python3
"""
Script pour initialiser le système d'authentification
Compatible avec database.py actuel
"""

import sys
import os
from pathlib import Path

# Ajouter le répertoire parent au PYTHONPATH
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.database import db_config
from werkzeug.security import generate_password_hash
import getpass

def init_auth_system():
    """Initialiser le système d'authentification"""
    
    print("="*60)
    print("🔐 Initialisation du système d'authentification")
    print("="*60)
    
    # Lire et exécuter le script SQL
    sql_file = Path(__file__).parent / 'add_auth_system.sql'
    
    if not sql_file.exists():
        print("❌ Fichier SQL non trouvé:", sql_file)
        return False
    
    print("\n📝 Lecture du script SQL...")
    with open(sql_file, 'r', encoding='utf-8') as f:
        sql_script = f.read()
    
    print("⚙️  Exécution du script SQL...")
    try:
        # Obtenir une connexion brute pour exécuter tout le script d'un coup
        conn = db_config.pool.getconn()
        cursor = conn.cursor()
        
        # Exécuter tout le script SQL en une seule fois
        cursor.execute(sql_script)
        conn.commit()
        
        cursor.close()
        db_config.pool.putconn(conn)
        
        print("✅ Script SQL exécuté avec succès")
        
    except Exception as e:
        print(f"❌ Erreur lors de l'exécution du SQL : {str(e)}")
        if 'conn' in locals():
            conn.rollback()
            db_config.pool.putconn(conn)
        return False
    
    # Vérifier les tables créées
    try:
        query = """
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_schema = 'public' 
        AND table_name IN ('users', 'auth_tokens', 'login_attempts')
        ORDER BY table_name
        """
        tables = db_config.execute_query(query)
        
        if tables:
            print(f"\n✅ {len(tables)} tables créées:")
            for table in tables:
                print(f"   - {table['table_name']}")
    except Exception as e:
        print(f"⚠️  Erreur lors de la vérification: {str(e)}")
    
    # Créer un admin personnalisé
    print("\n👤 Création d'un compte administrateur personnalisé")
    print("-" * 60)
    
    username = input("Nom d'utilisateur (admin): ").strip() or "admin"
    nom = input("Nom : ").strip() or "Administrateur"
    prenom = input("Prénom : ").strip() or "Système"
    email = input("Email : ").strip() or "admin@bank.bf"
    
    while True:
        password = getpass.getpass("Mot de passe (min 8 caractères): ")
        confirm = getpass.getpass("Confirmer le mot de passe : ")
        
        if password == confirm:
            if len(password) < 8:
                print("❌ Le mot de passe doit contenir au moins 8 caractères")
                continue
            break
        else:
            print("❌ Les mots de passe ne correspondent pas")
    
    # Hasher le mot de passe
    password_hash = generate_password_hash(password)
    
    # Insérer l'admin dans la base de données
    # UTILISATION DIRECTE DU POOL POUR CONTRÔLER LES COMMITS
    conn = None
    cursor = None
    try:
        # Obtenir une connexion dédiée
        conn = db_config.pool.getconn()
        cursor = conn.cursor()
        
        # D'abord vérifier si le client existe déjà
        cursor.execute("SELECT client_id FROM clients WHERE email = %s", [email])
        existing_client = cursor.fetchone()
        
        if existing_client:
            # Le client existe déjà
            client_id = existing_client[0]
            print(f"\nℹ️  Client existant trouvé (ID: {client_id})")
        else:
            # Créer un nouveau client
            cursor.execute("""
                INSERT INTO clients (nom, prenom, email, telephone, date_naissance)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING client_id
            """, [nom, prenom, email, '+22600000000', '1990-01-01'])
            
            result = cursor.fetchone()
            if not result:
                print("❌ Erreur lors de la création du client")
                conn.rollback()
                return False
            
            client_id = result[0]
            # COMMIT IMMÉDIAT pour que le client existe dans la DB
            conn.commit()
            print(f"\n✅ Nouveau client créé (ID: {client_id})")
        
        # Vérifier si l'utilisateur existe déjà
        cursor.execute("""
            SELECT user_id FROM users WHERE username = %s OR email = %s
        """, [username, email])
        existing_user = cursor.fetchone()
        
        if existing_user:
            # Mettre à jour l'utilisateur existant
            cursor.execute("""
                UPDATE users 
                SET password_hash = %s, client_id = %s, role = 'admin', 
                    is_active = TRUE, is_verified = TRUE
                WHERE username = %s OR email = %s
                RETURNING user_id
            """, [password_hash, client_id, username, email])
            
            result = cursor.fetchone()
            conn.commit()
            
            if result:
                print(f"\n✅ Administrateur mis à jour avec succès!")
                print(f"   ID: {result[0]}")
                print(f"   Username: {username}")
                print(f"   Email: {email}")
        else:
            # Créer un nouvel utilisateur
            cursor.execute("""
                INSERT INTO users (client_id, username, password_hash, email, role, is_active, is_verified)
                VALUES (%s, %s, %s, %s, 'admin', TRUE, TRUE)
                RETURNING user_id
            """, [client_id, username, password_hash, email])
            
            result = cursor.fetchone()
            conn.commit()
            
            if result:
                print(f"\n✅ Administrateur créé avec succès!")
                print(f"   ID: {result[0]}")
                print(f"   Username: {username}")
                print(f"   Email: {email}")
        
    except Exception as e:
        print(f"❌ Erreur lors de la création de l'admin : {str(e)}")
        if conn:
            conn.rollback()
        import traceback
        traceback.print_exc()
        return False
    finally:
        if cursor:
            cursor.close()
        if conn:
            db_config.pool.putconn(conn)
    
    print("\n" + "="*60)
    print("✅ Système d'authentification initialisé avec succès!")
    print("="*60)
    print("\n📋 Prochaines étapes :")
    print("   1. Redémarrez l'application Flask")
    print("   2. Accédez à http://localhost:5000/auth/admin/login")
    print(f"   3. Connectez-vous avec : {username}")
    print("\n")
    
    return True

def create_test_client():
    """Créer un client de test"""
    print("\n👥 Création d'un client de test")
    print("-" * 60)
    
    password_hash = generate_password_hash("password123")
    
    conn = None
    cursor = None
    try:
        # Obtenir une connexion dédiée
        conn = db_config.pool.getconn()
        cursor = conn.cursor()
        
        # Vérifier si le client existe déjà
        cursor.execute("SELECT client_id FROM clients WHERE email = %s", ['client@test.bf'])
        existing_client = cursor.fetchone()
        
        if existing_client:
            client_id = existing_client[0]
            print(f"ℹ️  Client de test existant (ID: {client_id})")
        else:
            # Créer le client
            cursor.execute("""
                INSERT INTO clients (nom, prenom, email, telephone, date_naissance)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING client_id
            """, ['Test', 'Client', 'client@test.bf', '+22670123456', '1990-01-01'])
            
            result = cursor.fetchone()
            if not result:
                print("❌ Erreur lors de la création du client")
                conn.rollback()
                return
            
            client_id = result[0]
            conn.commit()  # Commit immédiatement
            print(f"✅ Nouveau client créé (ID: {client_id})")
        
        # Vérifier si l'utilisateur existe déjà
        cursor.execute("""
            SELECT user_id FROM users WHERE username = %s OR email = %s
        """, ['testclient', 'client@test.bf'])
        existing_user = cursor.fetchone()
        
        if existing_user:
            print(f"ℹ️  Client de test déjà existant")
            print(f"   Username: testclient")
            print(f"   Email: client@test.bf")
            print(f"   Mot de passe: password123")
        else:
            # Créer l'utilisateur
            cursor.execute("""
                INSERT INTO users (client_id, username, password_hash, email, role, is_active, is_verified)
                VALUES (%s, %s, %s, %s, 'client', TRUE, TRUE)
                RETURNING user_id
            """, [client_id, 'testclient', password_hash, 'client@test.bf'])
            
            result = cursor.fetchone()
            conn.commit()
            
            if result:
                print(f"✅ Client de test créé")
                print(f"   Username: testclient")
                print(f"   Email: client@test.bf")
                print(f"   Mot de passe: password123")
    
    except Exception as e:
        print(f"❌ Erreur : {str(e)}")
        if conn:
            conn.rollback()
        import traceback
        traceback.print_exc()
    finally:
        if cursor:
            cursor.close()
        if conn:
            db_config.pool.putconn(conn)

if __name__ == '__main__':
    try:
        if init_auth_system():
            # Demander si on veut créer un client de test
            create_test = input("\n❓ Créer un client de test ? (o/N) : ").lower()
            if create_test == 'o':
                create_test_client()
    
    except KeyboardInterrupt:
        print("\n\n⚠️  Opération annulée par l'utilisateur")
    except Exception as e:
        print(f"\n❌ Erreur inattendue : {str(e)}")
        import traceback
        traceback.print_exc()