"""Script pour ajouter la colonne active à la table reponses_predefinies"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from config.database import db_config


def fix_reponses_table():
    """Ajouter la colonne active si elle n'existe pas"""
    
    print("\n" + "="*80)
    print("🔧 CORRECTION DE LA TABLE reponses_predefinies")
    print("="*80 + "\n")
    
    try:
        # Vérifier si la colonne existe
        check_query = """
        SELECT column_name 
        FROM information_schema.columns 
        WHERE table_name = 'reponses_predefinies' AND column_name = 'active'
        """
        exists = db_config.execute_query(check_query)
        
        if exists:
            print("  ⏭️  La colonne 'active' existe déjà")
        else:
            # Ajouter la colonne
            alter_query = """
            ALTER TABLE reponses_predefinies 
            ADD COLUMN active BOOLEAN DEFAULT TRUE
            """
            db_config.execute_query(alter_query, fetch=False, commit=True)
            print("  ✅ Colonne 'active' ajoutée avec succès")
        
        # Vérifier la structure finale
        print("\n📋 Structure actuelle de la table reponses_predefinies:")
        structure_query = """
        SELECT column_name, data_type, is_nullable, column_default
        FROM information_schema.columns
        WHERE table_name = 'reponses_predefinies'
        ORDER BY ordinal_position
        """
        columns = db_config.execute_query(structure_query)
        
        for col in columns:
            nullable = "NULL" if col['is_nullable'] == 'YES' else "NOT NULL"
            default = f"DEFAULT {col['column_default']}" if col['column_default'] else ""
            print(f"  • {col['column_name']:<25} {col['data_type']:<15} {nullable} {default}")
        
    except Exception as e:
        print(f"  ❌ Erreur: {str(e)}")
        raise
    
    print("\n" + "="*80)
    print("✨ Correction terminée!")
    print("="*80 + "\n")


if __name__ == '__main__':
    try:
        fix_reponses_table()
    except Exception as e:
        print(f"\n❌ Erreur fatale: {str(e)}\n")
        sys.exit(1)