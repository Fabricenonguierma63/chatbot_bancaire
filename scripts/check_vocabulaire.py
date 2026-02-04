"""Script pour vérifier et corriger la table vocabulaire"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from config.database import db_config


def check_vocabulaire():
    """Vérifier l'état de la table vocabulaire"""
    
    print("\n" + "="*80)
    print("📚 DIAGNOSTIC DE LA TABLE VOCABULAIRE")
    print("="*80 + "\n")
    
    # 1. Vérifier si la table existe
    print("1️⃣  Vérification de l'existence de la table...")
    check_table = """
    SELECT EXISTS (
        SELECT FROM information_schema.tables 
        WHERE table_name = 'vocabulaire'
    )
    """
    exists = db_config.execute_query(check_table)[0]['exists']
    
    if not exists:
        print("   ❌ La table 'vocabulaire' n'existe pas!")
        print("   💡 Créez-la avec votre script SQL d'initialisation")
        return False
    
    print("   ✅ La table existe\n")
    
    # 2. Vérifier la structure
    print("2️⃣  Structure de la table vocabulaire:")
    structure_query = """
    SELECT column_name, data_type, is_nullable
    FROM information_schema.columns
    WHERE table_name = 'vocabulaire'
    ORDER BY ordinal_position
    """
    columns = db_config.execute_query(structure_query)
    
    for col in columns:
        nullable = "NULL" if col['is_nullable'] == 'YES' else "NOT NULL"
        print(f"   • {col['column_name']:<20} {col['data_type']:<15} {nullable}")
    
    print()
    
    # 3. Compter les mots
    print("3️⃣  Contenu de la table...")
    count_query = "SELECT COUNT(*) as total FROM vocabulaire"
    count = db_config.execute_query(count_query)[0]['total']
    
    print(f"   📊 Nombre de mots: {count}\n")
    
    if count == 0:
        print("   ⚠️  La table est vide!\n")
        return False
    
    # 4. Afficher un échantillon
    print("4️⃣  Échantillon de mots (10 premiers):")
    sample_query = """
    SELECT mot, frequence_document, score_idf
    FROM vocabulaire
    ORDER BY frequence_document DESC
    LIMIT 10
    """
    samples = db_config.execute_query(sample_query)
    
    for sample in samples:
        idf = sample['score_idf'] if sample['score_idf'] else 'NULL'
        print(f"   • {sample['mot']:<20} (freq: {sample['frequence_document']}, idf: {idf})")
    
    print()
    
    # 5. Vérifier les scores IDF
    print("5️⃣  Vérification des scores IDF...")
    idf_query = """
    SELECT 
        COUNT(*) as total,
        COUNT(score_idf) as avec_idf,
        COUNT(*) - COUNT(score_idf) as sans_idf
    FROM vocabulaire
    """
    idf_stats = db_config.execute_query(idf_query)[0]
    
    print(f"   • Total: {idf_stats['total']} mots")
    print(f"   • Avec IDF: {idf_stats['avec_idf']}")
    print(f"   • Sans IDF: {idf_stats['sans_idf']}")
    
    if idf_stats['sans_idf'] > 0:
        print(f"\n   ⚠️  {idf_stats['sans_idf']} mots sans score IDF")
        print("   💡 Exécutez: SELECT calculer_idf_scores();")
    
    print()
    
    # 6. Vérifier la fonction calculer_idf_scores
    print("6️⃣  Vérification de la fonction calculer_idf_scores()...")
    check_function = """
    SELECT EXISTS (
        SELECT FROM pg_proc 
        WHERE proname = 'calculer_idf_scores'
    )
    """
    func_exists = db_config.execute_query(check_function)[0]['exists']
    
    if func_exists:
        print("   ✅ La fonction existe")
    else:
        print("   ❌ La fonction n'existe pas!")
        print("   💡 Créez-la avec votre script SQL d'initialisation")
    
    print()
    
    # 7. Recommandations
    print("="*80)
    print("💡 RECOMMANDATIONS")
    print("="*80 + "\n")
    
    if count == 0:
        print("   🔴 PROBLÈME: La table vocabulaire est vide")
        print("   📝 Le vocabulaire devrait être construit automatiquement depuis les patterns")
        print()
        print("   Solutions possibles:")
        print("   1. Vérifiez que la fonction 'construire_vocabulaire()' existe")
        print("   2. Exécutez manuellement: SELECT construire_vocabulaire();")
        print("   3. Vérifiez les triggers sur la table patterns_entrainement")
        print()
    elif idf_stats['sans_idf'] > 0:
        print("   🟡 Les scores IDF doivent être calculés")
        print("   👉 Exécutez: SELECT calculer_idf_scores();")
        print()
    else:
        print("   ✅ La table vocabulaire est correctement remplie")
        print()
    
    print("="*80 + "\n")
    
    return count > 0


def rebuild_vocabulary():
    """Reconstruire le vocabulaire depuis les patterns"""
    
    print("\n" + "="*80)
    print("🔨 RECONSTRUCTION DU VOCABULAIRE")
    print("="*80 + "\n")
    
    print("1️⃣  Vérification de la fonction construire_vocabulaire()...")
    check_function = """
    SELECT EXISTS (
        SELECT FROM pg_proc 
        WHERE proname = 'construire_vocabulaire'
    )
    """
    func_exists = db_config.execute_query(check_function)[0]['exists']
    
    if not func_exists:
        print("   ❌ La fonction construire_vocabulaire() n'existe pas!")
        print("   💡 Vous devez la créer dans votre schéma SQL")
        return False
    
    print("   ✅ La fonction existe\n")
    
    print("2️⃣  Reconstruction du vocabulaire...")
    try:
        db_config.call_function('construire_vocabulaire')
        print("   ✅ Vocabulaire reconstruit\n")
    except Exception as e:
        print(f"   ❌ Erreur: {str(e)}\n")
        return False
    
    print("3️⃣  Calcul des scores IDF...")
    try:
        db_config.call_function('calculer_idf_scores')
        print("   ✅ Scores IDF calculés\n")
    except Exception as e:
        print(f"   ❌ Erreur: {str(e)}\n")
        return False
    
    # Vérifier le résultat
    count_query = "SELECT COUNT(*) as total FROM vocabulaire"
    count = db_config.execute_query(count_query)[0]['total']
    
    print(f"   📊 Nombre de mots: {count}\n")
    
    print("="*80)
    print("✨ Reconstruction terminée!")
    print("="*80 + "\n")
    
    return True


if __name__ == '__main__':
    try:
        has_vocab = check_vocabulaire()
        
        if not has_vocab:
            response = input("Voulez-vous reconstruire le vocabulaire ? (oui/non): ")
            if response.lower() in ['oui', 'o', 'yes', 'y']:
                rebuild_vocabulary()
    
    except Exception as e:
        print(f"\n❌ Erreur fatale: {str(e)}\n")
        import traceback
        traceback.print_exc()
        sys.exit(1)