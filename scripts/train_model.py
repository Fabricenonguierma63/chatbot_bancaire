#!/usr/bin/env python3
"""
Script pour entraîner/réentraîner le modèle NLP
Calcule les scores TF-IDF et prépare le vocabulaire
"""
import sys
import math
from pathlib import Path
from collections import Counter, defaultdict

# Ajouter le répertoire parent au path pour les imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.database import db_config
from nlp.preprocessor import TextPreprocessor
from utils.logger import logger

def calculate_idf_scores():
    """
    Calculer les scores IDF (Inverse Document Frequency) pour le vocabulaire
    IDF = log(N / df) où N = nombre total de documents, df = nombre de documents contenant le terme
    """
    print("\n" + "="*70)
    print("📊 CALCUL DES SCORES IDF")
    print("="*70 + "\n")
    
    # 1. Récupérer tous les patterns depuis la BDD
    query_patterns = """
    SELECT 
        p.pattern_id,
        p.texte_pattern,
        i.nom_intention,
        p.poids
    FROM patterns_entrainement p
    JOIN intentions i ON p.intention_id = i.intention_id
    WHERE i.active = TRUE
    """
    
    patterns = db_config.execute_query(query_patterns)
    
    if not patterns or len(patterns) == 0:
        logger.error("❌ Aucun pattern trouvé. Chargez d'abord les intentions avec load_intents.py")
        return False
    
    logger.info(f"✅ {len(patterns)} patterns chargés")
    
    # 2. Prétraiter tous les patterns
    preprocessor = TextPreprocessor()
    
    documents = []  # Liste de listes de tokens
    document_terms = []  # Ensemble de termes uniques par document
    all_terms = Counter()  # Tous les termes avec leur fréquence
    
    logger.info("🔄 Prétraitement des patterns...")
    
    for pattern in patterns:
        texte = pattern['texte_pattern']
        tokens = preprocessor.pretraiter(texte)
        
        documents.append(tokens)
        document_terms.append(set(tokens))
        all_terms.update(tokens)
    
    N = len(documents)  # Nombre total de documents
    logger.info(f"✅ {N} documents prétraités")
    logger.info(f"✅ {len(all_terms)} termes uniques trouvés")
    
    # 3. Calculer les scores IDF
    logger.info("📊 Calcul des scores IDF...")
    
    idf_scores = {}
    
    for term in all_terms:
        # df = nombre de documents contenant le terme
        df = sum(1 for doc_terms in document_terms if term in doc_terms)
        
        # IDF = log(N / df)
        # Ajout de 1 au dénominateur pour éviter division par zéro
        idf = math.log(N / (df + 1))
        
        idf_scores[term] = idf
    
    logger.info(f"✅ Scores IDF calculés pour {len(idf_scores)} termes")
    
    # 4. Sauvegarder dans la base de données
    logger.info("💾 Sauvegarde du vocabulaire en base...")
    
    # Vider le vocabulaire existant
    db_config.execute_query("DELETE FROM vocabulaire", fetch=False)
    
    # Insérer le nouveau vocabulaire
    insert_query = """
    INSERT INTO vocabulaire (mot, frequence, idf_score)
    VALUES (%s, %s, %s)
    ON CONFLICT (mot) DO UPDATE 
    SET frequence = EXCLUDED.frequence, 
        idf_score = EXCLUDED.idf_score
    """
    
    inserted = 0
    for term, idf in idf_scores.items():
        frequence = all_terms[term]
        try:
            db_config.execute_query(
                insert_query,
                [term, frequence, idf],
                fetch=False
            )
            inserted += 1
        except Exception as e:
            logger.warning(f"⚠️  Erreur insertion terme '{term}': {e}")
    
    logger.info(f"✅ {inserted} termes sauvegardés en base")
    
    # 5. Statistiques
    print("\n" + "="*70)
    print("📈 STATISTIQUES DU VOCABULAIRE")
    print("="*70 + "\n")
    
    # Termes les plus fréquents
    print("🔝 Top 10 termes les plus fréquents:")
    for term, freq in all_terms.most_common(10):
        idf = idf_scores[term]
        print(f"   {term:<20} Fréquence: {freq:>4}  IDF: {idf:.4f}")
    
    # Termes avec IDF le plus élevé (plus discriminants)
    print("\n🎯 Top 10 termes les plus discriminants (IDF élevé):")
    sorted_by_idf = sorted(idf_scores.items(), key=lambda x: x[1], reverse=True)
    for term, idf in sorted_by_idf[:10]:
        freq = all_terms[term]
        print(f"   {term:<20} IDF: {idf:.4f}  Fréquence: {freq:>4}")
    
    print("\n" + "="*70)
    print("✅ ENTRAÎNEMENT TERMINÉ")
    print("="*70)
    
    return True

def build_intent_vectors():
    """
    Construire les vecteurs TF-IDF pour chaque intention
    (Optionnel - pour pré-calculer et optimiser)
    """
    print("\n📊 Construction des vecteurs d'intentions...")
    
    # Cette fonction est optionnelle car les vecteurs sont calculés
    # à la volée par IntentClassifier.charger_modele()
    
    logger.info("ℹ️  Les vecteurs d'intentions seront calculés au démarrage de l'app")
    
    return True

def verify_training():
    """Vérifier que l'entraînement s'est bien passé"""
    print("\n" + "="*70)
    print("🔍 VÉRIFICATION DE L'ENTRAÎNEMENT")
    print("="*70 + "\n")
    
    # Vérifier le vocabulaire
    vocab_query = """
    SELECT COUNT(*) as count, 
           AVG(idf_score) as avg_idf,
           MIN(idf_score) as min_idf,
           MAX(idf_score) as max_idf
    FROM vocabulaire
    WHERE idf_score IS NOT NULL
    """
    
    vocab_stats = db_config.execute_query(vocab_query)
    
    if not vocab_stats or vocab_stats[0]['count'] == 0:
        print("❌ ERREUR: Vocabulaire vide\n")
        return False
    
    stats = vocab_stats[0]
    print("✅ Vocabulaire:")
    print(f"   • Termes: {stats['count']}")
    print(f"   • IDF moyen: {stats['avg_idf']:.4f}")
    print(f"   • IDF min: {stats['min_idf']:.4f}")
    print(f"   • IDF max: {stats['max_idf']:.4f}")
    
    # Vérifier les intentions
    intent_query = """
    SELECT COUNT(*) as count FROM intentions WHERE active = TRUE
    """
    
    intent_stats = db_config.execute_query(intent_query)
    
    if intent_stats:
        print(f"\n✅ Intentions actives: {intent_stats[0]['count']}")
    
    # Vérifier les patterns
    pattern_query = """
    SELECT COUNT(*) as count FROM patterns_entrainement
    """
    
    pattern_stats = db_config.execute_query(pattern_query)
    
    if pattern_stats:
        print(f"✅ Patterns d'entraînement: {pattern_stats[0]['count']}")
    
    print("\n" + "="*70)
    print("✅ MODÈLE PRÊT À L'EMPLOI")
    print("="*70)
    
    return True

def test_model():
    """Tester le modèle avec quelques exemples"""
    print("\n" + "="*70)
    print("🧪 TEST DU MODÈLE")
    print("="*70 + "\n")
    
    try:
        from nlp.nlp_engine import NLPEngine
        
        nlp = NLPEngine()
        
        test_cases = [
            "Quel est mon solde ?",
            "Je veux faire un virement",
            "Mes dernières transactions",
            "Bloquer ma carte",
            "Signaler une fraude",
            "Bonjour",
            "Au revoir",
            "Parler à un conseiller"
        ]
        
        print("🧪 Tests de détection d'intention:\n")
        
        for test in test_cases:
            result = nlp.analyser(test)
            intention = result['intention_principale']
            confiance = result['confiance_principale']
            
            if confiance > 0.5:
                status = "✅"
            elif confiance > 0.3:
                status = "🟡"
            else:
                status = "❌"
            
            print(f"{status} \"{test}\"")
            print(f"   → {intention} (confiance: {confiance:.2%})\n")
        
        return True
    
    except Exception as e:
        logger.error(f"❌ Erreur lors du test: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Fonction principale"""
    print("\n" + "="*70)
    print("🤖 ENTRAÎNEMENT DU MODÈLE NLP")
    print("="*70)
    
    # 1. Calculer les scores IDF
    if not calculate_idf_scores():
        logger.error("❌ Échec du calcul des scores IDF")
        return False
    
    # 2. Construire les vecteurs (optionnel)
    build_intent_vectors()
    
    # 3. Vérifier l'entraînement
    if not verify_training():
        logger.error("❌ Échec de la vérification")
        return False
    
    # 4. Tester le modèle
    print("\n💡 Voulez-vous tester le modèle maintenant ? (oui/non): ", end='')
    response = input().strip().lower()
    
    if response in ['oui', 'yes', 'y', 'o']:
        test_model()
    
    print("\n🎉 Entraînement terminé avec succès !")
    print("\n💡 Prochaines étapes:")
    print("   1. Redémarrer l'application: python app.py")
    print("   2. Tester le chatbot dans l'interface web")
    print("   3. Ajuster les patterns si nécessaire\n")
    
    return True

if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n⚠️  Entraînement interrompu par l'utilisateur")
        sys.exit(1)
    except Exception as e:
        logger.error(f"❌ Erreur fatale: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)