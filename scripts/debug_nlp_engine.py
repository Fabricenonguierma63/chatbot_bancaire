"""Script pour déboguer le moteur NLP et comprendre pourquoi le vocabulaire est vide"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from config.database import db_config


def debug_nlp_data():
    """Vérifier les données disponibles pour l'entraînement"""
    
    print("\n" + "="*80)
    print("🔍 DIAGNOSTIC DU MOTEUR NLP")
    print("="*80 + "\n")
    
    # 1. Vérifier les intentions
    print("1️⃣  Vérification des intentions...")
    query_intents = """
    SELECT intention_id, nom_intention, categorie, active
    FROM intentions
    ORDER BY intention_id
    """
    intents = db_config.execute_query(query_intents)
    
    if not intents:
        print("   ❌ Aucune intention trouvée dans la base de données!")
        print("   💡 Exécutez: python scripts/load_intents.py")
        return
    
    print(f"   ✅ {len(intents)} intentions trouvées\n")
    for intent in intents:
        status = "✅" if intent['active'] else "❌"
        print(f"      {status} [{intent['intention_id']}] {intent['nom_intention']} ({intent['categorie']})")
    
    # 2. Vérifier les patterns
    print(f"\n2️⃣  Vérification des patterns d'entraînement...")
    query_patterns = """
    SELECT i.nom_intention, COUNT(p.pattern_id) as nb_patterns
    FROM intentions i
    LEFT JOIN patterns_entrainement p ON i.intention_id = p.intention_id
    GROUP BY i.intention_id, i.nom_intention
    ORDER BY i.nom_intention
    """
    patterns = db_config.execute_query(query_patterns)
    
    total_patterns = sum(p['nb_patterns'] for p in patterns)
    print(f"   ✅ {total_patterns} patterns au total\n")
    
    for pattern in patterns:
        count = pattern['nb_patterns']
        status = "✅" if count > 0 else "⚠️ "
        print(f"      {status} {pattern['nom_intention']}: {count} patterns")
    
    # 3. Vérifier un échantillon de patterns
    print(f"\n3️⃣  Échantillon de patterns (5 premiers)...")
    query_sample = """
    SELECT i.nom_intention, p.texte_pattern
    FROM patterns_entrainement p
    JOIN intentions i ON p.intention_id = i.intention_id
    LIMIT 5
    """
    samples = db_config.execute_query(query_sample)
    
    if samples:
        for sample in samples:
            print(f"      • [{sample['nom_intention']}] {sample['texte_pattern']}")
    else:
        print("      ❌ Aucun pattern trouvé!")
    
    # 4. Vérifier les réponses
    print(f"\n4️⃣  Vérification des réponses prédéfinies...")
    query_responses = """
    SELECT i.nom_intention, COUNT(r.reponse_id) as nb_reponses
    FROM intentions i
    LEFT JOIN reponses_predefinies r ON i.intention_id = r.intention_id
    GROUP BY i.intention_id, i.nom_intention
    ORDER BY i.nom_intention
    """
    responses = db_config.execute_query(query_responses)
    
    total_responses = sum(r['nb_reponses'] for r in responses)
    print(f"   ℹ️  {total_responses} réponses au total\n")
    
    for response in responses:
        count = response['nb_reponses']
        status = "✅" if count > 0 else "⚠️ "
        print(f"      {status} {response['nom_intention']}: {count} réponses")
    
    # 5. Vérifier les fichiers du modèle
    print(f"\n5️⃣  Vérification des fichiers du modèle...")
    model_files = [
        'data/models/tfidf_vectorizer.pkl',
        'data/models/intent_classifier.pkl',
        'data/models/label_encoder.pkl',
        'data/models/vocabulary.json'
    ]
    
    for model_file in model_files:
        if os.path.exists(model_file):
            size = os.path.getsize(model_file)
            print(f"      ✅ {model_file} ({size} bytes)")
        else:
            print(f"      ❌ {model_file} (manquant)")
    
    # 6. Lire le vocabulaire si disponible
    print(f"\n6️⃣  Contenu du vocabulaire...")
    vocab_file = 'data/models/vocabulary.json'
    
    if os.path.exists(vocab_file):
        import json
        with open(vocab_file, 'r', encoding='utf-8') as f:
            vocab = json.load(f)
        
        print(f"      📊 Taille du vocabulaire: {len(vocab)} mots")
        
        if vocab:
            # Afficher les 10 premiers mots
            words = list(vocab.keys())[:10]
            print(f"      📝 Premiers mots: {', '.join(words)}")
        else:
            print(f"      ⚠️  Le fichier existe mais le vocabulaire est vide!")
    else:
        print(f"      ❌ Fichier vocabulary.json non trouvé")
    
    # 7. Recommandations
    print(f"\n{'='*80}")
    print("💡 RECOMMANDATIONS")
    print(f"{'='*80}\n")
    
    if total_patterns == 0:
        print("   ⚠️  Aucun pattern trouvé!")
        print("   👉 Exécutez: python scripts/load_intents.py")
    elif total_patterns < 50:
        print(f"   ⚠️  Peu de patterns ({total_patterns})")
        print("   👉 Ajoutez plus de patterns dans data/intents/")
    else:
        print(f"   ✅ Nombre de patterns suffisant ({total_patterns})")
    
    if not os.path.exists('data/models/vocabulary.json'):
        print("   ⚠️  Modèle non entraîné")
        print("   👉 Exécutez: python scripts/train_model.py")
    
    print(f"\n{'='*80}\n")


if __name__ == '__main__':
    try:
        debug_nlp_data()
    except Exception as e:
        print(f"\n❌ Erreur: {str(e)}\n")
        import traceback
        traceback.print_exc()
        sys.exit(1)