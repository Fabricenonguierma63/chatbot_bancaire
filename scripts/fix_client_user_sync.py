#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script de synchronisation complète users ↔ clients
Version corrigée avec diagnostic complet
"""

import sys
import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import datetime

# Configuration (ajustez selon votre .env)
DB_CONFIG = {
    'host': 'localhost',
    'port': 5436,
    'database': 'chatbot_bancaire',
    'user': 'postgres',
    'password': 'Fabrice1998'  # ⚠️ À changer selon votre config
}

def print_section(title):
    """Affiche une section formatée"""
    print(f"\n{'='*70}")
    print(f"🔧 {title}")
    print('='*70)

def execute_sql(cursor, sql, params=None, fetch=False):
    """Exécute une requête SQL avec gestion d'erreur"""
    try:
        cursor.execute(sql, params)
        if fetch:
            return cursor.fetchall()
        return True
    except Exception as e:
        print(f"  ❌ Erreur SQL: {e}")
        return None if fetch else False

def main():
    print_section("DIAGNOSTIC ET RÉPARATION COMPLÈTE")
    
    try:
        # Connexion
        print("\n🔌 Connexion à PostgreSQL...")
        conn = psycopg2.connect(**DB_CONFIG, cursor_factory=RealDictCursor)
        cursor = conn.cursor()
        print("  ✅ Connecté")
        
        # ==========================================
        # ÉTAPE 1 : Diagnostic complet du schéma
        # ==========================================
        print_section("ÉTAPE 1 : Diagnostic du schéma")
        
        # Structure de la table users
        result = execute_sql(cursor, """
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns 
            WHERE table_name = 'users'
            ORDER BY ordinal_position
        """, fetch=True)
        
        if result:
            print(f"\n  📋 Table 'users' ({len(result)} colonnes):")
            user_columns = {}
            for col in result:
                nullable = "NULL" if col['is_nullable'] == 'YES' else "NOT NULL"
                print(f"     • {col['column_name']} ({col['data_type']}) - {nullable}")
                user_columns[col['column_name']] = col['data_type']
        
        # Structure de la table clients
        result = execute_sql(cursor, """
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns 
            WHERE table_name = 'clients'
            ORDER BY ordinal_position
        """, fetch=True)
        
        if result:
            print(f"\n  📋 Table 'clients' ({len(result)} colonnes):")
            client_columns = {}
            for col in result:
                nullable = "NULL" if col['is_nullable'] == 'YES' else "NOT NULL"
                print(f"     • {col['column_name']} ({col['data_type']}) - {nullable}")
                client_columns[col['column_name']] = col['data_type']
        
        # ==========================================
        # ÉTAPE 2 : Analyse des données
        # ==========================================
        print_section("ÉTAPE 2 : Analyse des données")
        
        # Compter les users
        result = execute_sql(cursor, "SELECT COUNT(*) as count FROM users", fetch=True)
        users_count = result[0]['count'] if result else 0
        print(f"\n  📊 Enregistrements dans 'users': {users_count}")
        
        # Lister les users
        result = execute_sql(cursor, """
            SELECT user_id, email, created_at
            FROM users
            ORDER BY user_id
        """, fetch=True)
        
        if result:
            print(f"\n  👥 Liste des users:")
            for u in result:
                print(f"     • user_id={u['user_id']}: {u['email']} (créé: {u['created_at']})")
        
        # Compter les clients
        result = execute_sql(cursor, "SELECT COUNT(*) as count FROM clients", fetch=True)
        clients_count = result[0]['count'] if result else 0
        print(f"\n  📊 Enregistrements dans 'clients': {clients_count}")
        
        # Lister les clients
        result = execute_sql(cursor, """
            SELECT client_id, nom, prenom, email
            FROM clients
            ORDER BY client_id
            LIMIT 10
        """, fetch=True)
        
        if result:
            print(f"\n  👤 Liste des clients (10 premiers):")
            for c in result:
                print(f"     • client_id={c['client_id']}: {c['nom']} {c['prenom']} - {c['email']}")
        
        # Trouver les users sans client (comparaison par user_id = client_id)
        result = execute_sql(cursor, """
            SELECT u.user_id, u.email
            FROM users u
            LEFT JOIN clients c ON u.user_id = c.client_id
            WHERE c.client_id IS NULL
        """, fetch=True)
        
        users_without_clients = result if result else []
        if users_without_clients:
            print(f"\n  ⚠️  {len(users_without_clients)} users SANS client correspondant:")
            for u in users_without_clients:
                print(f"     - user_id={u['user_id']}: {u['email']}")
        
        # Trouver les sessions orphelines
        result = execute_sql(cursor, """
            SELECT DISTINCT s.client_id
            FROM sessions_conversation s
            LEFT JOIN clients c ON s.client_id = c.client_id
            WHERE c.client_id IS NULL
            ORDER BY s.client_id
        """, fetch=True)
        
        orphan_sessions = result if result else []
        if orphan_sessions:
            print(f"\n  ⚠️  {len(orphan_sessions)} client_id avec sessions orphelines:")
            for s in orphan_sessions:
                print(f"     - client_id={s['client_id']}")
        
        # Rollback pour effacer l'erreur de transaction précédente
        conn.rollback()
        
        # ==========================================
        # ÉTAPE 3 : Proposer les corrections
        # ==========================================
        print_section("ÉTAPE 3 : Corrections proposées")
        
        corrections_needed = []
        
        if users_without_clients:
            corrections_needed.append(f"Créer {len(users_without_clients)} clients manquants")
        
        if orphan_sessions:
            corrections_needed.append(f"Supprimer {len(orphan_sessions)} sessions orphelines")
        
        # Vérifier les comptes manquants
        result = execute_sql(cursor, """
            SELECT COUNT(*) as count
            FROM clients c
            LEFT JOIN comptes_bancaires cb ON c.client_id = cb.client_id
            WHERE cb.compte_id IS NULL
        """, fetch=True)
        clients_without_accounts = result[0]['count'] if result else 0
        
        if clients_without_accounts > 0:
            corrections_needed.append(f"Créer {clients_without_accounts} comptes bancaires manquants")
        
        if not corrections_needed:
            print("\n  ✅ Aucune correction nécessaire !")
            return
        
        print("\n  📋 Corrections à effectuer:")
        for i, correction in enumerate(corrections_needed, 1):
            print(f"     {i}. {correction}")
        
        if input("\n  ⚠️  Voulez-vous procéder aux corrections ? (oui/non): ").lower() != 'oui':
            print("\n  ❌ Annulé par l'utilisateur")
            return
        
        # ==========================================
        # ÉTAPE 4 : Appliquer les corrections
        # ==========================================
        print_section("ÉTAPE 4 : Application des corrections")
        
        # 4.1 : Créer les clients manquants depuis users
        if users_without_clients:
            print("\n  🔨 Création des clients manquants...")
            for user in users_without_clients:
                # Extraire nom et prénom de l'email
                email_parts = user['email'].split('@')[0].split('.')
                nom = email_parts[-1].capitalize() if email_parts else 'Client'
                prenom = email_parts[0].capitalize() if len(email_parts) > 1 else 'Nouveau'
                
                sql = """
                    INSERT INTO clients 
                    (client_id, nom, prenom, email, telephone, date_naissance, date_creation, actif)
                    VALUES 
                    (%s, %s, %s, %s, '', '1990-01-01', NOW(), TRUE)
                    ON CONFLICT (client_id) DO NOTHING
                """
                params = (user['user_id'], nom, prenom, user['email'])
                
                if execute_sql(cursor, sql, params):
                    print(f"     ✅ Client créé: client_id={user['user_id']} ({nom} {prenom})")
                else:
                    print(f"     ❌ Échec pour user_id={user['user_id']}")
            
            conn.commit()
            print("  ✅ Clients créés et committés")
        
        # 4.2 : Supprimer les sessions orphelines
        if orphan_sessions:
            print("\n  🗑️  Suppression des sessions orphelines...")
            orphan_ids = [s['client_id'] for s in orphan_sessions]
            
            # Supprimer d'abord les messages
            result = execute_sql(cursor, """
                DELETE FROM messages 
                WHERE session_id IN (
                    SELECT session_id FROM sessions_conversation 
                    WHERE client_id = ANY(%s)
                )
            """, (orphan_ids,))
            
            # Puis les sessions
            result = execute_sql(cursor, """
                DELETE FROM sessions_conversation 
                WHERE client_id = ANY(%s)
            """, (orphan_ids,))
            
            conn.commit()
            print(f"  ✅ Sessions supprimées pour client_ids: {orphan_ids}")
        
        # 4.3 : Créer des comptes pour les clients sans compte
        if clients_without_accounts > 0:
            print("\n  🏦 Création des comptes bancaires...")
            result = execute_sql(cursor, """
                SELECT c.client_id, c.nom, c.prenom
                FROM clients c
                LEFT JOIN comptes_bancaires cb ON c.client_id = cb.client_id
                WHERE cb.compte_id IS NULL
            """, fetch=True)
            
            if result:
                for client in result:
                    sql = """
                        INSERT INTO comptes_bancaires 
                        (client_id, numero_compte, type_compte, solde, devise, statut, date_ouverture)
                        VALUES 
                        (%s, 'FR76' || LPAD(%s::TEXT, 20, '0'), 'courant', 1000.00, 'EUR', 'actif', NOW())
                    """
                    params = (client['client_id'], client['client_id'])
                    
                    if execute_sql(cursor, sql, params):
                        print(f"     ✅ Compte créé pour {client['nom']} {client['prenom']}")
                
                conn.commit()
                print(f"  ✅ {len(result)} comptes bancaires créés")
        
        # ==========================================
        # ÉTAPE 5 : Vérification finale
        # ==========================================
        print_section("ÉTAPE 5 : Vérification finale")
        
        result = execute_sql(cursor, """
            SELECT 
                (SELECT COUNT(*) FROM users) as users_count,
                (SELECT COUNT(*) FROM clients) as clients_count,
                (SELECT COUNT(*) FROM comptes_bancaires) as comptes_count,
                (SELECT COUNT(*) FROM sessions_conversation) as sessions_count
        """, fetch=True)
        
        if result:
            stats = result[0]
            print(f"""
  📊 Statistiques finales:
     • Users:           {stats['users_count']}
     • Clients:         {stats['clients_count']}
     • Comptes:         {stats['comptes_count']}
     • Sessions:        {stats['sessions_count']}
            """)
        
        # Vérifier l'intégrité users ↔ clients
        result = execute_sql(cursor, """
            SELECT COUNT(*) as count
            FROM users u
            LEFT JOIN clients c ON u.user_id = c.client_id
            WHERE c.client_id IS NULL
        """, fetch=True)
        
        orphans = result[0]['count'] if result else 0
        if orphans == 0:
            print("  ✅ Tous les users ont un client correspondant")
        else:
            print(f"  ⚠️  {orphans} users sans client (incohérence)")
        
        # Vérifier les sessions orphelines
        result = execute_sql(cursor, """
            SELECT COUNT(DISTINCT s.client_id) as count
            FROM sessions_conversation s
            LEFT JOIN clients c ON s.client_id = c.client_id
            WHERE c.client_id IS NULL
        """, fetch=True)
        
        orphan_sess = result[0]['count'] if result else 0
        if orphan_sess == 0:
            print("  ✅ Toutes les sessions ont un client valide")
        else:
            print(f"  ⚠️  {orphan_sess} sessions orphelines restantes")
        
        print_section("✅ RÉPARATION TERMINÉE")
        print("\n💡 Lancez maintenant: python app.py\n")
        
        cursor.close()
        conn.close()
        
    except psycopg2.Error as e:
        print(f"\n❌ Erreur PostgreSQL: {e}")
        if conn:
            conn.rollback()
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Erreur inattendue: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()