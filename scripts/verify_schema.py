"""Script pour vérifier la structure de la base de données"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from config.database import db_config


def check_table_structure(table_name):
    """Afficher la structure d'une table"""
    query = """
    SELECT column_name, data_type, character_maximum_length, is_nullable, column_default
    FROM information_schema.columns
    WHERE table_name = %s
    ORDER BY ordinal_position
    """
    columns = db_config.execute_query(query, [table_name])
    
    print(f"\n📋 Structure de la table '{table_name}':")
    print("-" * 80)
    if columns:
        for col in columns:
            nullable = "NULL" if col['is_nullable'] == 'YES' else "NOT NULL"
            print(f"  • {col['column_name']:<20} {col['data_type']:<15} {nullable}")
    else:
        print(f"  ⚠️  La table '{table_name}' n'existe pas!")


def check_all_tables():
    """Vérifier toutes les tables principales"""
    tables = ['clients', 'comptes_bancaires', 'transactions', 'cartes_bancaires']
    
    print("\n" + "="*80)
    print("🔍 VÉRIFICATION DE LA STRUCTURE DE LA BASE DE DONNÉES")
    print("="*80)
    
    for table in tables:
        check_table_structure(table)
    
    print("\n" + "="*80)


if __name__ == '__main__':
    check_all_tables()