#!/usr/bin/env python3
# scripts/fix_admin_table.py - Corriger la structure de la table admin_users

import sys
import os
from pathlib import Path

# Ajouter le répertoire parent au PYTHONPATH
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.database import db_config

def check_table_structure():
    """Vérifier la structure actuelle de la table"""
    try:
        query = """
            SELECT column_name, data_type 
            FROM information_schema.columns 
            WHERE table_name = 'admin_users'
            ORDER BY ordinal_position
        """
        
        columns = db_config.execute_query(query)
        
        if not columns:
            print("❌ La table 'admin_users' n'existe pas")
            return None
        
        print("\n📊 Structure actuelle de la table 'admin_users':")
        print("-" * 60)
        for col in columns:
            print(f"  • {col['column_name']:25} {col['data_type']}")
        print("-" * 60)
        
        return {col['column_name']: col['data_type'] for col in columns}
        
    except Exception as e:
        print(f"❌ Erreur: {str(e)}")
        return None

def add_missing_columns():
    """Ajouter les colonnes manquantes"""
    try:
        print("\n🔧 Ajout des colonnes manquantes...")
        
        # Liste des colonnes à ajouter
        columns_to_add = [
            ("nom", "VARCHAR(100)"),
            ("prenom", "VARCHAR(100)"),
            ("derniere_connexion", "TIMESTAMP"),
            ("date_modification", "TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
        ]
        
        current_structure = check_table_structure()
        
        if not current_structure:
            return False
        
        added = 0
        for col_name, col_type in columns_to_add:
            if col_name not in current_structure:
                try:
                    alter_query = f"""
                        ALTER TABLE admin_users 
                        ADD COLUMN {col_name} {col_type}
                    """
                    db_config.execute_query(alter_query, fetch=False)
                    print(f"  ✅ Colonne '{col_name}' ajoutée")
                    added += 1
                except Exception as e:
                    print(f"  ⚠️  Erreur pour '{col_name}': {str(e)}")
            else:
                print(f"  ℹ️  Colonne '{col_name}' existe déjà")
        
        if added > 0:
            print(f"\n✅ {added} colonne(s) ajoutée(s) avec succès")
        else:
            print("\n✅ Toutes les colonnes existent déjà")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Erreur: {str(e)}")
        return False

def fix_constraints():
    """Ajouter/corriger les contraintes"""
    try:
        print("\n🔧 Vérification des contraintes...")
        
        # Vérifier la contrainte CHECK sur role
        check_query = """
            SELECT constraint_name 
            FROM information_schema.constraint_column_usage 
            WHERE table_name = 'admin_users' 
            AND constraint_name LIKE '%role%'
        """
        
        result = db_config.execute_query(check_query)
        
        if not result:
            print("  ℹ️  Ajout de la contrainte CHECK sur 'role'...")
            constraint_query = """
                ALTER TABLE admin_users 
                ADD CONSTRAINT admin_users_role_check 
                CHECK (role IN ('super_admin', 'admin', 'viewer'))
            """
            try:
                db_config.execute_query(constraint_query, fetch=False)
                print("  ✅ Contrainte CHECK ajoutée")
            except Exception as e:
                if "already exists" in str(e).lower():
                    print("  ℹ️  Contrainte CHECK existe déjà")
                else:
                    print(f"  ⚠️  Erreur: {str(e)}")
        else:
            print("  ✅ Contrainte CHECK existe déjà")
        
        return True
        
    except Exception as e:
        print(f"❌ Erreur: {str(e)}")
        return False

def create_indexes():
    """Créer les index manquants"""
    try:
        print("\n🔧 Création des index...")
        
        indexes = [
            ("idx_admin_username", "username"),
            ("idx_admin_email", "email"),
            ("idx_admin_role", "role")
        ]
        
        for idx_name, col_name in indexes:
            try:
                create_idx_query = f"""
                    CREATE INDEX IF NOT EXISTS {idx_name} 
                    ON admin_users({col_name})
                """
                db_config.execute_query(create_idx_query, fetch=False)
                print(f"  ✅ Index '{idx_name}' créé/vérifié")
            except Exception as e:
                print(f"  ⚠️  Erreur pour '{idx_name}': {str(e)}")
        
        return True
        
    except Exception as e:
        print(f"❌ Erreur: {str(e)}")
        return False

def verify_admin_count():
    """Vérifier le nombre d'admins"""
    try:
        query = "SELECT COUNT(*) as count FROM admin_users"
        result = db_config.execute_query(query)
        
        if result:
            count = result[0]['count']
            print(f"\n📊 Nombre d'administrateurs: {count}")
            
            if count == 0:
                print("\n⚠️  Aucun administrateur trouvé!")
                print("💡 Exécutez: python scripts/init_auth_system.py")
        
    except Exception as e:
        print(f"❌ Erreur: {str(e)}")

def main():
    print("\n" + "="*70)
    print("🔧 CORRECTION DE LA TABLE ADMIN_USERS")
    print("="*70)
    
    try:
        # Vérifier la structure actuelle
        current = check_table_structure()
        
        if not current:
            print("\n❌ La table n'existe pas. Exécutez d'abord:")
            print("   python scripts/init_auth_system.py")
            return
        
        # Demander confirmation
        print("\n⚠️  Cette opération va modifier la structure de la table.")
        confirm = input("Continuer ? (o/N): ").strip().lower()
        
        if confirm != 'o':
            print("❌ Opération annulée")
            return
        
        # Ajouter les colonnes manquantes
        if not add_missing_columns():
            print("\n❌ Échec de l'ajout des colonnes")
            return
        
        # Corriger les contraintes
        fix_constraints()
        
        # Créer les index
        create_indexes()
        
        # Vérifier la nouvelle structure
        print("\n" + "="*70)
        print("📊 NOUVELLE STRUCTURE")
        print("="*70)
        check_table_structure()
        
        # Vérifier le nombre d'admins
        verify_admin_count()
        
        print("\n" + "="*70)
        print("✅ CORRECTION TERMINÉE AVEC SUCCÈS")
        print("="*70)
        print("\n💡 Vous pouvez maintenant utiliser:")
        print("   python scripts/create_admin.py")
        print("\n" + "="*70 + "\n")
        
    except Exception as e:
        print(f"\n❌ ERREUR: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    try:
        # Tester la connexion
        print("🔌 Test de connexion à la base de données...")
        db_config.test_connection()
        print("✅ Connexion établie\n")
        
        main()
        
    except KeyboardInterrupt:
        print("\n\n👋 Interruption par l'utilisateur. Au revoir!\n")
    except Exception as e:
        print(f"\n❌ ERREUR FATALE: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)