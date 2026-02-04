"""Script pour corriger la fonction de trigger d'audit"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from config.database import db_config


def fix_audit_trigger():
    """Corriger la fonction de trigger d'audit"""
    
    print("\n" + "="*80)
    print("🔧 CORRECTION DU TRIGGER D'AUDIT")
    print("="*80 + "\n")
    
    # Supprimer l'ancienne fonction
    print("1️⃣  Suppression de l'ancienne fonction...")
    drop_query = "DROP FUNCTION IF EXISTS audit_trigger_function() CASCADE"
    db_config.execute_query(drop_query, fetch=False, commit=True)
    print("   ✅ Ancienne fonction supprimée\n")
    
    # Créer la nouvelle fonction
    print("2️⃣  Création de la nouvelle fonction d'audit...")
    create_function = """
    CREATE OR REPLACE FUNCTION audit_trigger_function()
    RETURNS TRIGGER AS $$
    DECLARE
        id_value INTEGER;
    BEGIN
        -- Déterminer l'ID selon la table
        IF TG_TABLE_NAME = 'clients' THEN
            IF TG_OP = 'DELETE' THEN
                id_value := OLD.client_id;
            ELSE
                id_value := NEW.client_id;
            END IF;
        ELSIF TG_TABLE_NAME = 'comptes_bancaires' THEN
            IF TG_OP = 'DELETE' THEN
                id_value := OLD.compte_id;
            ELSE
                id_value := NEW.compte_id;
            END IF;
        ELSIF TG_TABLE_NAME = 'transactions' THEN
            IF TG_OP = 'DELETE' THEN
                id_value := OLD.transaction_id;
            ELSE
                id_value := NEW.transaction_id;
            END IF;
        ELSIF TG_TABLE_NAME = 'cartes_bancaires' THEN
            IF TG_OP = 'DELETE' THEN
                id_value := OLD.carte_id;
            ELSE
                id_value := NEW.carte_id;
            END IF;
        END IF;

        -- Enregistrer l'audit selon l'opération
        IF TG_OP = 'INSERT' THEN
            INSERT INTO logs_audit (table_concernee, action, id_enregistrement, donnees_apres)
            VALUES (TG_TABLE_NAME, 'INSERT', id_value, row_to_json(NEW));
            
        ELSIF TG_OP = 'UPDATE' THEN
            INSERT INTO logs_audit (table_concernee, action, id_enregistrement, donnees_avant, donnees_apres)
            VALUES (TG_TABLE_NAME, 'UPDATE', id_value, row_to_json(OLD), row_to_json(NEW));
            
        ELSIF TG_OP = 'DELETE' THEN
            INSERT INTO logs_audit (table_concernee, action, id_enregistrement, donnees_avant)
            VALUES (TG_TABLE_NAME, 'DELETE', id_value, row_to_json(OLD));
        END IF;

        -- Retourner la ligne appropriée
        IF TG_OP = 'DELETE' THEN
            RETURN OLD;
        ELSE
            RETURN NEW;
        END IF;
    END;
    $$ LANGUAGE plpgsql
    """
    db_config.execute_query(create_function, fetch=False, commit=True)
    print("   ✅ Nouvelle fonction créée\n")
    
    # Recréer les triggers
    print("3️⃣  Recréation des triggers...")
    tables = [
        ('clients', 'audit_clients'),
        ('comptes_bancaires', 'audit_comptes'),
        ('transactions', 'audit_transactions'),
        ('cartes_bancaires', 'audit_cartes')
    ]
    
    for table_name, trigger_name in tables:
        # Supprimer le trigger s'il existe
        drop_trigger = f"DROP TRIGGER IF EXISTS {trigger_name} ON {table_name}"
        db_config.execute_query(drop_trigger, fetch=False, commit=True)
        
        # Créer le nouveau trigger
        create_trigger = f"""
        CREATE TRIGGER {trigger_name}
            AFTER INSERT OR UPDATE OR DELETE ON {table_name}
            FOR EACH ROW EXECUTE FUNCTION audit_trigger_function()
        """
        db_config.execute_query(create_trigger, fetch=False, commit=True)
        print(f"   ✅ Trigger '{trigger_name}' créé sur '{table_name}'")
    
    print("\n" + "="*80)
    print("✨ Triggers d'audit corrigés avec succès!")
    print("="*80 + "\n")


if __name__ == '__main__':
    try:
        fix_audit_trigger()
    except Exception as e:
        print(f"\n❌ Erreur: {str(e)}\n")
        sys.exit(1)