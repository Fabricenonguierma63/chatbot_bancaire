"""Script pour construire le vocabulaire directement en Python"""
import os
import sys
import re
from collections import Counter
import math

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from config.database import db_config


def preprocess_text(text):
    """Prétraiter un texte pour extraire les mots"""
    # Convertir en minuscules
    text = text.lower()
    
    # Supprimer la ponctuation et caractères spéciaux
    text = re.sub(r'[^\w\s]', ' ', text)
    
    # Diviser en mots
    words = text.split()
    
    # Filtrer les mots trop courts
    words = [w for w in words if len(w) >= 2]
    
    return words


def build_vocabulary():
    """Construire le vocabulaire depuis les patterns"""
    
    print("\n" + "="*80)
    print("🔨 CONSTRUCTION DU VOCABULAIRE")
    print("="*80 + "\n")
    
    # 1. Récupérer tous les patterns
    print("1️⃣  Récupération des patterns...")
    query = """
    SELECT p.pattern_id, p.texte_pattern
    FROM patterns_entrainement p
    JOIN intentions i ON p.intention_id = i.intention_id
    WHERE i.active = TRUE
    """
    patterns = db_config.execute_query(query)
    print(f"   ✅ {len(patterns)} patterns récupérés\n")
    
    if not patterns:
        print("   ❌ Aucun pattern trouvé!")
        return False
    
    # 2. Extraire tous les mots
    print("2️⃣  Extraction des mots...")
    word_count = Counter()
    document_count = Counter()  # Nombre de documents contenant chaque mot
    
    for pattern in patterns:
        text = pattern['texte_pattern']
        words = preprocess_text(text)
        
        # Compter la fréquence totale
        word_count.update(words)
        
        # Compter dans combien de documents chaque mot apparaît
        unique_words = set(words)
        document_count.update(unique_words)
    
    unique_words = len(word_count)
    total_words = sum(word_count.values())
    
    print(f"   📊 {unique_words} mots uniques")
    print(f"   📊 {total_words} mots au total\n")
    
    # 3. Vider la table vocabulaire
    print("3️⃣  Nettoyage de la table vocabulaire...")
    db_config.execute_query("TRUNCATE TABLE vocabulaire CASCADE", fetch=False, commit=True)
    print("   ✅ Table vidée\n")
    
    # 4. Insérer les mots
    print("4️⃣  Insertion des mots dans la base...")
    
    total_docs = len(patterns)
    inserted = 0
    
    for word, freq in word_count.items():
        # Calculer le score IDF
        doc_freq = document_count[word]
        idf_score = math.log((total_docs + 1) / (doc_freq + 1)) + 1
        
        query = """
        INSERT INTO vocabulaire (mot, frequence, idf_score)
        VALUES (%s, %s, %s)
        ON CONFLICT (mot) DO UPDATE
        SET frequence = EXCLUDED.frequence,
            idf_score = EXCLUDED.idf_score
        """
        
        try:
            db_config.execute_query(query, [word, freq, idf_score], fetch=False, commit=True)
            inserted += 1
            
            if inserted % 50 == 0:
                print(f"   ... {inserted}/{unique_words} mots insérés")
        
        except Exception as e:
            print(f"   ⚠️  Erreur pour '{word}': {str(e)}")
    
    print(f"   ✅ {inserted} mots insérés\n")
    
    # 5. Afficher les mots les plus fréquents
    print("5️⃣  Top 15 des mots les plus fréquents:")
    
    query_top = """
    SELECT mot, frequence, idf_score
    FROM vocabulaire
    ORDER BY frequence DESC
    LIMIT 15
    """
    
    top_words = db_config.execute_query(query_top)
    
    for i, word in enumerate(top_words, 1):
        print(f"   {i:2d}. {word['mot']:<15} (freq: {word['frequence']:3d}, idf: {word['idf_score']:.3f})")
    
    print()
    
    # 6. Statistiques finales
    print("="*80)
    print("📊 RÉSUMÉ")
    print("="*80)
    print(f"   • Patterns analysés: {len(patterns)}")
    print(f"   • Mots uniques: {unique_words}")
    print(f"   • Mots insérés: {inserted}")
    print("="*80 + "\n")
    
    return True


def verify_vocabulary():
    """Vérifier que le vocabulaire est bien construit"""
    
    print("\n" + "="*80)
    print("✅ VÉRIFICATION DU VOCABULAIRE")
    print("="*80 + "\n")
    
    count_query = "SELECT COUNT(*) as total FROM vocabulaire"
    count = db_config.execute_query(count_query)[0]['total']
    
    print(f"   📊 Nombre de mots dans le vocabulaire: {count}\n")
    
    if count > 0:
        # Vérifier les scores IDF
        idf_query = """
        SELECT 
            COUNT(*) as total,
            COUNT(idf_score) as avec_idf,
            AVG(idf_score) as idf_moyen
        FROM vocabulaire
        """
        stats = db_config.execute_query(idf_query)[0]
        
        print(f"   • Mots avec IDF: {stats['avec_idf']}/{stats['total']}")
        print(f"   • Score IDF moyen: {stats['idf_moyen']:.3f}\n")
        
        print("   ✅ Vocabulaire construit avec succès!")
    else:
        print("   ❌ Le vocabulaire est toujours vide!")
    
    print("\n" + "="*80 + "\n")
    
    return count > 0


if __name__ == '__main__':
    try:
        success = build_vocabulary()
        
        if success:
            verify_vocabulary()
            
            print("💡 Prochaine étape:")
            print("   python scripts/train_model.py\n")
    
    except Exception as e:
        print(f"\n❌ Erreur fatale: {str(e)}\n")
        import traceback
        traceback.print_exc()
        sys.exit(1)