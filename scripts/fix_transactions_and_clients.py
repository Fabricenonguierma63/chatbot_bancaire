#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script pour réparer les transactions et la table clients
"""

import psycopg2
from psycopg2.extras import RealDictCursor

DB_CONFIG = {
    'host': 'localhost',
    'port': 5436,
    'database': 'chatbot_bancaire',
    'user': 'postgres',
    'password': 'Fabrice1998'  # ⚠️ À changer
}

def main():
    print("\n" + "="*70)
    print("🔧 RÉPARATION TRANSACTIONS ET CLIENTS")
    print("="*70)
    
    try:
        conn = psycopg2.connect(**DB_CONFIG, cursor_factory=RealDictCursor)
        cursor = conn.cursor()
        print("\n✅ Connecté à PostgreSQL")
        
        # ==========================================
        # 1. Vérifier les transactions invalides
        # ==========================================
        print("\n📋 Analyse des transactions...")
        
        cursor.execute("""
            SELECT statut, COUNT(*) as count
            FROM transactions
            GROUP BY statut
        """)
        
        statuts = cursor.fetchall()
        if statuts:
            print("\n  Statuts actuels:")
            for s in statuts:
                print(f"     • {s['statut']}: {s['count']} transaction(s)")
        
        # Trouver les statuts invalides
        cursor.execute("""
            SELECT transaction_id, statut
            FROM transactions
            WHERE statut NOT IN ('en_attente', 'effectuee', 'rejetee', 'annulee')
        """)
        
        invalid = cursor.fetchall()
        if invalid:
            print(f"\n  ⚠️  {len(invalid)} transactions avec statut invalide:")
            for t in invalid:
                print(f"     • transaction_id={t['transaction_id']}: '{t['statut']}'")
            
            # Corriger
            print("\n  🔨 Correction des statuts invalides...")
            cursor.execute("""
                UPDATE transactions
                SET statut = 'effectuee'
                WHERE statut NOT IN ('en_attente', 'effectuee', 'rejetee', 'annulee')
            """)
            conn.commit()
            print(f"  ✅ {cursor.rowcount} transactions corrigées")
        else:
            print("  ✅ Tous les statuts sont valides")
        
        # ==========================================
        # 2. Ajouter la contrainte proprement
        # ==========================================
        print("\n🔨 Ajout de la contrainte chk_statut_transaction...")
        
        # Supprimer l'ancienne si elle existe
        cursor.execute("""
            ALTER TABLE transactions 
            DROP CONSTRAINT IF EXISTS chk_statut_transaction
        """)
        
        # Ajouter la nouvelle
        cursor.execute("""
            ALTER TABLE transactions 
            ADD CONSTRAINT chk_statut_transaction 
            CHECK (statut IN ('en_attente', 'effectuee', 'rejetee', 'annulee'))
        """)
        
        conn.commit()
        print("  ✅ Contrainte ajoutée")
        
        # ==========================================
        # 3. Vérifier la table clients
        # ==========================================
        print("\n📋 Vérification de la table clients...")
        
        cursor.execute("""
            SELECT column_name
            FROM information_schema.columns
            WHERE table_name = 'clients'
            ORDER BY ordinal_position
        """)
        
        columns = [row['column_name'] for row in cursor.fetchall()]
        print(f"\n  Colonnes présentes: {', '.join(columns)}")
        
        # Ajouter la colonne 'actif' si elle manque
        if 'actif' not in columns:
            print("\n  🔨 Ajout de la colonne 'actif'...")
            cursor.execute("""
                ALTER TABLE clients
                ADD COLUMN actif BOOLEAN DEFAULT TRUE
            """)
            conn.commit()
            print("  ✅ Colonne 'actif' ajoutée")
        else:
            print("  ✅ Colonne 'actif' existe déjà")
        
        # ==========================================
        # 4. Statistiques finales
        # ==========================================
        print("\n📊 Statistiques finales:")
        
        cursor.execute("""
            SELECT 
                (SELECT COUNT(*) FROM clients) as clients,
                (SELECT COUNT(*) FROM comptes_bancaires) as comptes,
                (SELECT COUNT(*) FROM transactions) as transactions
        """)
        
        stats = cursor.fetchone()
        print(f"""
     • Clients:       {stats['clients']}
     • Comptes:       {stats['comptes']}
     • Transactions:  {stats['transactions']}
        """)
        
        print("\n" + "="*70)
        print("✅ RÉPARATION TERMINÉE")
        print("="*70 + "\n")
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        print(f"\n❌ Erreur: {e}")
        if conn:
            conn.rollback()

if __name__ == "__main__":
    main()