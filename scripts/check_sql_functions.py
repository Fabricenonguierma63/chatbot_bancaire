"""Script pour vérifier les fonctions SQL nécessaires"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from config.database import db_config


def check_sql_functions():
    """Vérifier toutes les fonctions SQL nécessaires"""
    
    print("\n" + "="*80)
    print("🔍 VÉRIFICATION DES FONCTIONS SQL")
    print("="*80 + "\n")
    
    # Liste des fonctions nécessaires
    required_functions = [
        'construire_vocabulaire',
        'calculer_idf_scores',
        'calculer_tfidf',
        'predire_intention'
    ]
    
    print("📋 Fonctions requises:\n")
    
    missing_functions = []
    
    for func_name in required_functions:
        query = """
        SELECT 
            p.proname as name,
            pg_get_functiondef(p.oid) as definition
        FROM pg_proc p
        JOIN pg_namespace n ON p.pronamespace = n.oid
        WHERE p.proname = %s AND n.nspname = 'public'
        """
        
        result = db_config.execute_query(query, [func_name])
        
        if result:
            print(f"   ✅ {func_name}()")
        else:
            print(f"   ❌ {func_name}() - MANQUANTE")
            missing_functions.append(func_name)
    
    print()
    
    if missing_functions:
        print("="*80)
        print("⚠️  FONCTIONS MANQUANTES")
        print("="*80 + "\n")
        
        for func in missing_functions:
            print(f"   • {func}()")
        
        print("\n💡 Ces fonctions doivent être créées dans votre base de données.")
        print("   Elles sont normalement dans votre script SQL d'initialisation.\n")
    else:
        print("="*80)
        print("✅ Toutes les fonctions nécessaires sont présentes!")
        print("="*80 + "\n")
    
    # Lister TOUTES les fonctions disponibles
    print("📚 Fonctions disponibles dans la base:\n")
    
    all_funcs_query = """
    SELECT 
        p.proname as name,
        pg_get_function_arguments(p.oid) as arguments
    FROM pg_proc p
    JOIN pg_namespace n ON p.pronamespace = n.oid
    WHERE n.nspname = 'public'
    AND p.prokind = 'f'
    ORDER BY p.proname
    """
    
    all_funcs = db_config.execute_query(all_funcs_query)
    
    for func in all_funcs:
        args = func['arguments'] if func['arguments'] else ''
        print(f"   • {func['name']}({args})")
    
    print("\n" + "="*80 + "\n")
    
    return len(missing_functions) == 0


if __name__ == '__main__':
    try:
        check_sql_functions()
    except Exception as e:
        print(f"\n❌ Erreur: {str(e)}\n")
        import traceback
        traceback.print_exc()
        sys.exit(1)