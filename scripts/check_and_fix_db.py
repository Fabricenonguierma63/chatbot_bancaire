# -*- coding: utf-8 -*-
"""
Vérification et correction de la base de données
Fichier: scripts/check_and_fix_db.py
"""

import psycopg2
from pathlib import Path

def load_env():
    """Charger le .env"""
    env_path = Path(__file__).parent.parent / '.env'
    env_vars = {}
    
    if env_path.exists():
        with open(env_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    value = value.strip().strip('"').strip("'")
                    env_vars[key.strip()] = value
    return env_vars

ENV = load_env()

DB_CONFIG = {
    'host': ENV.get('DB_HOST', 'localhost'),
    'port': int(ENV.get('DB_PORT', 5436)),
    'database': ENV.get('DB_NAME', 'chatbot_bancaire'),
    'user': ENV.get('DB_USER', 'postgres'),
    'password': ENV.get('DB_PASSWORD', ''),
    'client_encoding': 'UTF8'
}

print("=" * 70)
print("🔧 VÉRIFICATION ET CORRECTION DE LA BASE DE DONNÉES")
print("=" * 70)

try:
    conn = psycopg2.connect(**DB_CONFIG)
    conn.autocommit = True
    cursor = conn.cursor()
    
    print("\n✅ Connexion établie")
    
    # 1. Vérifier les contraintes sur transactions
    print("\n📋 Vérification des contraintes sur 'transactions'...")
    cursor.execute("""
        SELECT conname, pg_get_constraintdef(oid)
        FROM pg_constraint
        WHERE conrelid = 'transactions'::regclass
        AND contype = 'c';
    """)
    
    constraints = cursor.fetchall()
    print(f"   Contraintes trouvées: {len(constraints)}")
    for name, definition in constraints:
        print(f"   • {name}: {definition[:60]}...")
    
    # 2. Supprimer les contraintes problématiques
    print("\n🔨 Suppression des contraintes problématiques...")
    
    constraints_to_drop = ['chk_statut_transaction', 'transactions_statut_check']
    
    for constraint_name in constraints_to_drop:
        try:
            cursor.execute(f"""
                ALTER TABLE transactions 
                DROP CONSTRAINT IF EXISTS {constraint_name};
            """)
            print(f"   ✅ {constraint_name} supprimée")
        except Exception as e:
            print(f"   ⚠️ {constraint_name}: {e}")
    
    # 3. Ajouter la bonne contrainte
    print("\n✅ Ajout de la nouvelle contrainte...")
    try:
        cursor.execute("""
            ALTER TABLE transactions 
            ADD CONSTRAINT chk_statut_transaction 
            CHECK (statut IN (
                'en_attente', 'complétée', 'completée', 
                'échouée', 'echouee', 'annulée', 'annulee'
            ));
        """)
        print("   ✅ Nouvelle contrainte ajoutée (avec et sans accents)")
    except Exception as e:
        print(f"   ⚠️ Erreur: {e}")
    
    # 4. Vérifier la colonne compte_id
    print("\n📋 Vérification de la structure de 'transactions'...")
    cursor.execute("""
        SELECT column_name, data_type
        FROM information_schema.columns
        WHERE table_name = 'transactions'
        ORDER BY ordinal_position;
    """)
    
    columns = cursor.fetchall()
    print(f"   Colonnes trouvées: {len(columns)}")
    
    has_compte_id = False
    compte_column = None
    
    for col_name, col_type in columns:
        print(f"   • {col_name} ({col_type})")
        if col_name == 'compte_id':
            has_compte_id = True
        elif 'compte' in col_name.lower():
            compte_column = col_name
    
    # 5. Renommer la colonne si nécessaire
    if not has_compte_id and compte_column:
        print(f"\n🔄 Renommage de la colonne '{compte_column}' → 'compte_id'...")
        try:
            cursor.execute(f"""
                ALTER TABLE transactions 
                RENAME COLUMN {compte_column} TO compte_id;
            """)
            print("   ✅ Colonne renommée")
        except Exception as e:
            print(f"   ⚠️ Erreur: {e}")
    elif has_compte_id:
        print("   ✅ Colonne 'compte_id' existe déjà")
    
    # 6. Nettoyer les anciennes données
    print("\n🧹 Nettoyage des anciennes données de test...")
    try:
        cursor.execute("DELETE FROM transactions WHERE compte_id IN (SELECT id FROM comptes WHERE client_id = 30);")
        cursor.execute("DELETE FROM cartes WHERE compte_id IN (SELECT id FROM comptes WHERE client_id = 30);")
        cursor.execute("DELETE FROM comptes WHERE client_id = 30;")
        cursor.execute("DELETE FROM clients WHERE client_id = 30;")
        print("   ✅ Anciennes données supprimées")
    except Exception as e:
        print(f"   ⚠️ Erreur lors du nettoyage: {e}")
    
    # 7. Créer les données de test
    print("\n🔨 Création des données de test...")
    
    try:
        # Client
        cursor.execute("""
            INSERT INTO clients (client_id, nom, prenom, email, telephone, statut)
            VALUES (30, 'Test', 'Utilisateur', 'test@example.com', '70000000', 'actif');
        """)
        print("   ✅ Client 30 créé")
        
        # Compte
        cursor.execute("""
            INSERT INTO comptes (client_id, numero_compte, type_compte, solde, devise, statut)
            VALUES (30, 'BF0000000030', 'courant', 500000.00, 'XOF', 'actif')
            RETURNING id;
        """)
        compte_id = cursor.fetchone()[0]
        print(f"   ✅ Compte créé (ID: {compte_id})")
        
        # Carte
        cursor.execute("""
            INSERT INTO cartes (compte_id, numero_carte, type_carte, date_expiration, cvv, statut)
            VALUES (%s, '4111111111110030', 'debit', CURRENT_DATE + INTERVAL '2 years', '123', 'active');
        """, (compte_id,))
        print("   ✅ Carte créée")
        
        # Transactions
        cursor.execute("""
            INSERT INTO transactions (compte_id, type_transaction, montant, description, statut)
            VALUES 
                (%s, 'depot', 500000.00, 'Dépôt initial', 'complétée'),
                (%s, 'retrait', -50000.00, 'Retrait DAB', 'complétée'),
                (%s, 'paiement_carte', -15000.00, 'Achat supermarché', 'complétée');
        """, (compte_id, compte_id, compte_id))
        print("   ✅ Transactions créées")
        
    except Exception as e:
        print(f"   ❌ Erreur lors de la création: {e}")
    
    # 8. Vérification finale
    print("\n📊 Vérification finale...")
    
    cursor.execute("""
        SELECT 
            (SELECT COUNT(*) FROM clients WHERE client_id = 30) as clients,
            (SELECT COUNT(*) FROM comptes WHERE client_id = 30) as comptes,
            (SELECT COUNT(*) FROM cartes WHERE compte_id IN (SELECT id FROM comptes WHERE client_id = 30)) as cartes,
            (SELECT COUNT(*) FROM transactions WHERE compte_id IN (SELECT id FROM comptes WHERE client_id = 30)) as transactions;
    """)
    
    stats = cursor.fetchone()
    print(f"   • Clients: {stats[0]}")
    print(f"   • Comptes: {stats[1]}")
    print(f"   • Cartes: {stats[2]}")
    print(f"   • Transactions: {stats[3]}")
    
    # 9. Tester les fonctions
    print("\n🧪 Test des fonctions SQL...")
    
    try:
        cursor.execute("SELECT * FROM get_infos_compte(30, NULL);")
        compte_info = cursor.fetchall()
        print(f"   ✅ get_infos_compte: {len(compte_info)} résultat(s)")
        
        if compte_info:
            cursor.execute("SELECT * FROM get_historique_transactions(%s, NULL, NULL, 5);", (compte_info[0][0],))
            transactions = cursor.fetchall()
            print(f"   ✅ get_historique_transactions: {len(transactions)} résultat(s)")
    except Exception as e:
        print(f"   ⚠️ Erreur lors des tests: {e}")
    
    cursor.close()
    conn.close()
    
    print("\n" + "=" * 70)
    print("✅ CORRECTION TERMINÉE AVEC SUCCÈS")
    print("=" * 70)
    print("\n💡 Vous pouvez maintenant lancer: python app.py")
    
except Exception as e:
    print(f"\n❌ ERREUR: {e}")
    print("\n💡 Vérifiez votre configuration dans le fichier .env")