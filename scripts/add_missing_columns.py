"""Script pour ajouter les colonnes manquantes dans la base de données"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from config.database import db_config


def add_missing_columns():
    """Ajouter les colonnes manquantes"""
    
    print("\n" + "="*80)
    print("🔧 AJOUT DES COLONNES MANQUANTES")
    print("="*80)
    
    migrations = [
        # Table clients
        {
            'table': 'clients',
            'column': 'telephone',
            'definition': 'VARCHAR(20)',
            'description': 'Numéro de téléphone du client'
        },
        {
            'table': 'clients',
            'column': 'date_naissance',
            'definition': 'DATE',
            'description': 'Date de naissance du client'
        },
        # Table comptes_bancaires
        {
            'table': 'comptes_bancaires',
            'column': 'type_compte',
            'definition': "VARCHAR(20) DEFAULT 'courant'",
            'description': 'Type de compte (courant, épargne)'
        },
        # Table transactions
        {
            'table': 'transactions',
            'column': 'type_transaction',
            'definition': 'VARCHAR(20)',
            'description': 'Type de transaction (debit, credit, virement)'
        },
        {
            'table': 'transactions',
            'column': 'description',
            'definition': 'TEXT',
            'description': 'Description de la transaction'
        },
        {
            'table': 'transactions',
            'column': 'statut',
            'definition': "VARCHAR(20) DEFAULT 'validé'",
            'description': 'Statut de la transaction'
        },
        # Table cartes_bancaires
        {
            'table': 'cartes_bancaires',
            'column': 'type_carte',
            'definition': "VARCHAR(20) DEFAULT 'debit'",
            'description': 'Type de carte (debit, credit)'
        },
        {
            'table': 'cartes_bancaires',
            'column': 'statut',
            'definition': "VARCHAR(20) DEFAULT 'active'",
            'description': 'Statut de la carte'
        },
    ]
    
    for migration in migrations:
        try:
            # Vérifier si la colonne existe déjà
            check_query = """
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name = %s AND column_name = %s
            """
            exists = db_config.execute_query(
                check_query, 
                [migration['table'], migration['column']]
            )
            
            if exists:
                print(f"  ⏭️  {migration['table']}.{migration['column']} existe déjà")
            else:
                # Ajouter la colonne
                alter_query = f"""
                ALTER TABLE {migration['table']} 
                ADD COLUMN {migration['column']} {migration['definition']}
                """
                db_config.execute_query(alter_query, fetch=False, commit=True)
                print(f"  ✅ {migration['table']}.{migration['column']} ajoutée - {migration['description']}")
                
        except Exception as e:
            print(f"  ❌ Erreur pour {migration['table']}.{migration['column']}: {str(e)}")
    
    print("\n" + "="*80)
    print("✨ Migration terminée!")
    print("="*80 + "\n")


if __name__ == '__main__':
    add_missing_columns()