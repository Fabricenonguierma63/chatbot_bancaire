#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script de diagnostic et réparation de la base de données
Fichier: scripts/diagnose_and_repair_db.py
"""

import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
import sys
import os
from pathlib import Path

# Charger les variables d'environnement
def load_env():
    """Charger le fichier .env de manière sécurisée"""
    env_path = Path(__file__).parent.parent / '.env'
    env_vars = {}
    
    if env_path.exists():
        try:
            with open(env_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        # Nettoyer les guillemets
                        value = value.strip().strip('"').strip("'")
                        env_vars[key.strip()] = value
        except Exception as e:
            print(f"⚠️ Erreur lecture .env: {e}")
    
    return env_vars

# Charger les variables d'environnement
ENV = load_env()

# Configuration DB
DB_CONFIG = {
    'host': ENV.get('DB_HOST', 'localhost'),
    'port': int(ENV.get('DB_PORT', 5436)),
    'database': ENV.get('DB_NAME', 'chatbot_bancaire'),
    'user': ENV.get('DB_USER', 'postgres'),
    'password': ENV.get('DB_PASSWORD', 'Fabrice1998'),
    'client_encoding': 'UTF8'
}

def test_connection():
    """Tester la connexion à la base de données"""
    print(f"\n🔌 Tentative de connexion à PostgreSQL...")
    print(f"   Host: {DB_CONFIG['host']}")
    print(f"   Port: {DB_CONFIG['port']}")
    print(f"   Database: {DB_CONFIG['database']}")
    print(f"   User: {DB_CONFIG['user']}")
    
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        cursor.execute("SELECT version();")
        version = cursor.fetchone()
        print(f"✅ Connexion réussie")
        print(f"   Version: {version[0][:50]}...")
        cursor.close()
        conn.close()
        return True
    except psycopg2.OperationalError as e:
        print(f"❌ Erreur de connexion PostgreSQL:")
        print(f"   {str(e)}")
        print(f"\n💡 Vérifiez:")
        print(f"   1. PostgreSQL est démarré")
        print(f"   2. Le port {DB_CONFIG['port']} est correct")
        print(f"   3. Le mot de passe dans .env est correct")
        return False
    except UnicodeDecodeError as e:
        print(f"❌ Erreur d'encodage:")
        print(f"   {str(e)}")
        print(f"\n💡 Solution: Vérifiez l'encodage de votre fichier .env")
        return False
    except Exception as e:
        print(f"❌ Erreur inattendue: {type(e).__name__}")
        print(f"   {str(e)}")
        return False

def list_tables():
    """Lister toutes les tables existantes"""
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
            ORDER BY table_name;
        """)
        
        tables = cursor.fetchall()
        
        print("\n📊 Tables existantes dans la base de données :")
        print("=" * 60)
        if tables:
            for table in tables:
                print(f"  • {table[0]}")
        else:
            print("  ⚠️ Aucune table trouvée !")
        
        cursor.close()
        conn.close()
        
        return [t[0] for t in tables]
        
    except Exception as e:
        print(f"❌ Erreur lors de la récupération des tables : {e}")
        return []

def check_required_tables():
    """Vérifier les tables requises"""
    required_tables = [
        'clients',
        'comptes',
        'cartes',
        'transactions',
        'sessions',
        'messages',
        'reponses',
        'audit_cartes'
    ]
    
    existing_tables = list_tables()
    
    print("\n🔍 Vérification des tables requises :")
    print("=" * 60)
    
    missing_tables = []
    for table in required_tables:
        if table in existing_tables:
            print(f"  ✅ {table}")
        else:
            print(f"  ❌ {table} - MANQUANTE")
            missing_tables.append(table)
    
    return missing_tables

def check_functions():
    """Vérifier les fonctions PostgreSQL"""
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT routine_name 
            FROM information_schema.routines 
            WHERE routine_schema = 'public' 
            AND routine_type = 'FUNCTION'
            ORDER BY routine_name;
        """)
        
        functions = cursor.fetchall()
        
        print("\n🔧 Fonctions PostgreSQL existantes :")
        print("=" * 60)
        if functions:
            for func in functions:
                print(f"  • {func[0]}")
        else:
            print("  ⚠️ Aucune fonction trouvée !")
        
        cursor.close()
        conn.close()
        
        return [f[0] for f in functions]
        
    except Exception as e:
        print(f"❌ Erreur lors de la récupération des fonctions : {e}")
        return []

def create_schema():
    """Créer le schéma complet de la base de données"""
    
    schema_sql = """
    -- ============================================================================
    -- CRÉATION DU SCHÉMA COMPLET DE LA BASE DE DONNÉES
    -- ============================================================================
    
    -- 1. TABLE CLIENTS
    CREATE TABLE IF NOT EXISTS clients (
        client_id SERIAL PRIMARY KEY,
        nom VARCHAR(100) NOT NULL,
        prenom VARCHAR(100) NOT NULL,
        email VARCHAR(150) UNIQUE NOT NULL,
        telephone VARCHAR(20),
        date_naissance DATE,
        adresse TEXT,
        date_inscription TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        statut VARCHAR(20) DEFAULT 'actif' CHECK (statut IN ('actif', 'inactif', 'suspendu'))
    );
    
    -- 2. TABLE COMPTES
    CREATE TABLE IF NOT EXISTS comptes (
        id SERIAL PRIMARY KEY,
        client_id INTEGER REFERENCES clients(client_id) ON DELETE CASCADE,
        numero_compte VARCHAR(50) UNIQUE NOT NULL,
        type_compte VARCHAR(30) DEFAULT 'courant' CHECK (type_compte IN ('courant', 'epargne', 'pro')),
        solde DECIMAL(15, 2) DEFAULT 0.00,
        devise VARCHAR(3) DEFAULT 'XOF',
        statut VARCHAR(20) DEFAULT 'actif' CHECK (statut IN ('actif', 'bloqué', 'fermé')),
        date_ouverture TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        date_modification TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    
    -- 3. TABLE CARTES
    CREATE TABLE IF NOT EXISTS cartes (
        carte_id SERIAL PRIMARY KEY,
        compte_id INTEGER REFERENCES comptes(id) ON DELETE CASCADE,
        numero_carte VARCHAR(16) UNIQUE NOT NULL,
        type_carte VARCHAR(20) DEFAULT 'debit' CHECK (type_carte IN ('debit', 'credit')),
        date_expiration DATE NOT NULL,
        cvv VARCHAR(3) NOT NULL,
        statut VARCHAR(20) DEFAULT 'active' CHECK (statut IN ('active', 'bloquée', 'expirée')),
        plafond_journalier DECIMAL(10, 2) DEFAULT 500000.00,
        date_creation TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        date_modification TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    
    -- 4. TABLE TRANSACTIONS
    CREATE TABLE IF NOT EXISTS transactions (
        transaction_id SERIAL PRIMARY KEY,
        compte_id INTEGER REFERENCES comptes(id) ON DELETE CASCADE,
        type_transaction VARCHAR(30) NOT NULL CHECK (type_transaction IN 
            ('depot', 'retrait', 'virement_entrant', 'virement_sortant', 'paiement_carte', 'frais')),
        montant DECIMAL(15, 2) NOT NULL,
        devise VARCHAR(3) DEFAULT 'XOF',
        description TEXT,
        reference VARCHAR(100) UNIQUE,
        statut VARCHAR(20) DEFAULT 'complétée' CHECK (statut IN ('en_attente', 'complétée', 'échouée', 'annulée')),
        date_transaction TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    
    -- 5. TABLE SESSIONS
    CREATE TABLE IF NOT EXISTS sessions (
        session_id SERIAL PRIMARY KEY,
        client_id INTEGER REFERENCES clients(client_id) ON DELETE CASCADE,
        session_token VARCHAR(255) UNIQUE NOT NULL,
        date_debut TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        date_fin TIMESTAMP,
        statut VARCHAR(20) DEFAULT 'active' CHECK (statut IN ('active', 'terminée', 'expirée'))
    );
    
    -- 6. TABLE MESSAGES
    CREATE TABLE IF NOT EXISTS messages (
        message_id SERIAL PRIMARY KEY,
        session_id INTEGER REFERENCES sessions(session_id) ON DELETE CASCADE,
        client_id INTEGER REFERENCES clients(client_id) ON DELETE CASCADE,
        message_texte TEXT NOT NULL,
        intention VARCHAR(50),
        confiance DECIMAL(3, 2),
        date_envoi TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    
    -- 7. TABLE REPONSES
    CREATE TABLE IF NOT EXISTS reponses (
        reponse_id SERIAL PRIMARY KEY,
        message_id INTEGER REFERENCES messages(message_id) ON DELETE CASCADE,
        reponse_texte TEXT NOT NULL,
        type_reponse VARCHAR(30) DEFAULT 'texte' CHECK (type_reponse IN ('texte', 'action', 'erreur')),
        date_reponse TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    
    -- 8. TABLE AUDIT_CARTES
    CREATE TABLE IF NOT EXISTS audit_cartes (
        audit_id SERIAL PRIMARY KEY,
        carte_id INTEGER REFERENCES cartes(carte_id) ON DELETE CASCADE,
        action VARCHAR(50) NOT NULL,
        raison TEXT,
        date_action TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    
    -- 9. INDEX POUR OPTIMISATION
    CREATE INDEX IF NOT EXISTS idx_comptes_client ON comptes(client_id);
    CREATE INDEX IF NOT EXISTS idx_cartes_compte ON cartes(compte_id);
    CREATE INDEX IF NOT EXISTS idx_transactions_compte ON transactions(compte_id);
    CREATE INDEX IF NOT EXISTS idx_sessions_client ON sessions(client_id);
    CREATE INDEX IF NOT EXISTS idx_messages_session ON messages(session_id);
    CREATE INDEX IF NOT EXISTS idx_reponses_message ON reponses(message_id);
    
    COMMIT;
    """
    
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()
        
        print("\n🔨 Création du schéma de la base de données...")
        print("=" * 60)
        
        cursor.execute(schema_sql)
        
        print("✅ Schéma créé avec succès !")
        
        cursor.close()
        conn.close()
        
        return True
        
    except Exception as e:
        print(f"❌ Erreur lors de la création du schéma : {e}")
        return False

def create_functions():
    """Créer les fonctions PostgreSQL"""
    
    # Lecture du fichier fix_sql_functions.sql
    script_dir = os.path.dirname(os.path.abspath(__file__))
    sql_file = os.path.join(script_dir, 'fix_sql_functions.sql')
    
    if not os.path.exists(sql_file):
        print(f"⚠️ Fichier {sql_file} introuvable")
        return False
    
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()
        
        print("\n🔨 Création des fonctions PostgreSQL...")
        print("=" * 60)
        
        with open(sql_file, 'r', encoding='utf-8') as f:
            sql_content = f.read()
            cursor.execute(sql_content)
        
        print("✅ Fonctions créées avec succès !")
        
        cursor.close()
        conn.close()
        
        return True
        
    except Exception as e:
        print(f"❌ Erreur lors de la création des fonctions : {e}")
        return False

def main():
    """Fonction principale"""
    print("\n" + "=" * 60)
    print("🔍 DIAGNOSTIC ET RÉPARATION DE LA BASE DE DONNÉES")
    print("=" * 60)
    
    # 1. Test de connexion
    if not test_connection():
        print("\n❌ Impossible de se connecter à la base de données")
        sys.exit(1)
    
    # 2. Vérification des tables
    missing_tables = check_required_tables()
    
    # 3. Vérification des fonctions
    check_functions()
    
    # 4. Réparation si nécessaire
    if missing_tables:
        print("\n⚠️ Tables manquantes détectées !")
        response = input("\n🔧 Voulez-vous créer le schéma complet ? (o/n) : ")
        
        if response.lower() == 'o':
            if create_schema():
                print("\n✅ Schéma créé avec succès")
                
                # Créer les fonctions
                response = input("\n🔧 Voulez-vous créer les fonctions SQL ? (o/n) : ")
                if response.lower() == 'o':
                    create_functions()
            else:
                print("\n❌ Échec de la création du schéma")
                sys.exit(1)
    else:
        print("\n✅ Toutes les tables requises sont présentes")
    
    print("\n" + "=" * 60)
    print("✅ DIAGNOSTIC TERMINÉ")
    print("=" * 60)

if __name__ == "__main__":
    main()