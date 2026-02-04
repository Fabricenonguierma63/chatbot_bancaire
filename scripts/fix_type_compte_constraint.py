#!/usr/bin/env python3
"""
Script pour vérifier et corriger la contrainte chk_type_compte
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.database import db_config

def fix_type_compte_constraint():
    """Corriger la contrainte de type_compte"""
    
    print("\n" + "="*70)
    print("🔧 Diagnostic et correction de la contrainte chk_type_compte")
    print("="*70 + "\n")
    
    try:
        # 1. Vérifier la contrainte actuelle
        print("📋 1. Vérification de la contrainte actuelle...\n")
        
        check_query = """
            SELECT constraint_name, check_clause
            FROM information_schema.check_constraints
            WHERE constraint_name LIKE '%type_compte%'
        """
        
        constraints = db_config.execute_query(check_query)
        
        if constraints:
            print("Contraintes trouvées :")
            for c in constraints:
                print(f"  • {c['constraint_name']}: {c['check_clause']}")
        else:
            print("  ⚠️  Aucune contrainte trouvée")
        
        # 2. Vérifier les valeurs existantes
        print("\n📊 2. Valeurs actuelles dans la table...\n")
        
        values_query = """
            SELECT DISTINCT type_compte, COUNT(*) as count
            FROM comptes_bancaires
            GROUP BY type_compte
        """
        
        values = db_config.execute_query(values_query)
        
        if values:
            print("Valeurs de type_compte existantes :")
            for v in values:
                print(f"  • '{v['type_compte']}': {v['count']} compte(s)")
        else:
            print("  ℹ️  Aucune donnée dans la table")
        
        # 3. Proposer la solution
        print("\n🔧 3. Application de la solution...\n")
        
        # Supprimer l'ancienne contrainte
        print("  → Suppression de l'ancienne contrainte...")
        drop_query = """
            ALTER TABLE comptes_bancaires 
            DROP CONSTRAINT IF EXISTS chk_type_compte
        """
        db_config.execute_query(drop_query, fetch=False)
        print("  ✅ Contrainte supprimée")
        
        # Créer la nouvelle contrainte (acceptant 'courant', 'epargne', 'professionnel')
        print("  → Création de la nouvelle contrainte...")
        create_query = """
            ALTER TABLE comptes_bancaires 
            ADD CONSTRAINT chk_type_compte 
            CHECK (type_compte IN ('courant', 'epargne', 'professionnel'))
        """
        db_config.execute_query(create_query, fetch=False)
        print("  ✅ Nouvelle contrainte créée")
        
        # 4. Vérification finale
        print("\n✅ 4. Vérification finale...\n")
        
        final_check = db_config.execute_query(check_query)
        
        if final_check:
            for c in final_check:
                print(f"  ✅ Contrainte active: {c['check_clause']}")
        
        print("\n" + "="*70)
        print("✅ Correction terminée avec succès !")
        print("="*70)
        print("\n💡 Valeurs acceptées pour type_compte :")
        print("   • 'courant' (compte courant)")
        print("   • 'epargne' (compte épargne)")
        print("   • 'professionnel' (compte professionnel)")
        print("\n")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Erreur : {str(e)}\n")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = fix_type_compte_constraint()
    sys.exit(0 if success else 1)