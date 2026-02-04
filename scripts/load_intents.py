#!/usr/bin/env python3
"""
Script pour charger/recharger les intentions depuis les fichiers JSON vers la BDD
Usage:
    python load_intents.py              # Charger toutes les intentions
    python load_intents.py --verify     # Vérifier les intentions en BDD
"""
import json
import sys
import os
from pathlib import Path

# Ajouter le répertoire parent au path pour les imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.database import db_config

INTENTS_DIR = Path(__file__).parent.parent / "data" / "intents"

def load_intent_from_file(filepath):
    """Charger une intention depuis un fichier JSON"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Validation basique
        if 'intent' not in data:
            print(f"❌ {filepath.name}: Champ 'intent' manquant")
            return None
        
        if 'patterns' not in data or not data['patterns']:
            print(f"❌ {filepath.name}: Champ 'patterns' vide ou manquant")
            return None
        
        return data
    
    except json.JSONDecodeError as e:
        print(f"❌ {filepath.name}: Erreur JSON - {e}")
        return None
    except Exception as e:
        print(f"❌ {filepath.name}: Erreur - {e}")
        return None

def clear_existing_data():
    """Supprimer toutes les intentions existantes"""
    try:
        print("🗑️  Suppression des données existantes...")
        
        # Supprimer dans l'ordre (contraintes FK)
        queries = [
            "DELETE FROM patterns_entrainement",
            "DELETE FROM reponses_predefinies",  # ← CORRIGÉ ICI
            "DELETE FROM intentions"
        ]
        
        for query in queries:
            db_config.execute_query(query, fetch=False)
        
        print("✅ Données existantes supprimées\n")
        return True
    
    except Exception as e:
        print(f"❌ Erreur suppression données: {e}")
        import traceback
        traceback.print_exc()
        return False

def insert_intention(intent_data):
    """Insérer une intention et ses patterns/réponses en BDD"""
    try:
        intent_name = intent_data['intent']
        patterns = intent_data.get('patterns', [])
        responses = intent_data.get('responses', [])
        
        # 1. Insérer l'intention
        insert_intent_query = """
        INSERT INTO intentions (nom_intention, description, active)
        VALUES (%s, %s, TRUE)
        RETURNING intention_id
        """
        
        description = f"Intention '{intent_name}' avec {len(patterns)} patterns"
        result = db_config.execute_query(
            insert_intent_query, 
            [intent_name, description]
        )
        
        if not result:
            print(f"❌ Échec insertion intention: {intent_name}")
            return False
        
        intention_id = result[0]['intention_id']
        
        # 2. Insérer les patterns
        insert_pattern_query = """
        INSERT INTO patterns_entrainement (intention_id, texte_pattern, poids)
        VALUES (%s, %s, %s)
        """
        
        patterns_inserted = 0
        for pattern in patterns:
            try:
                db_config.execute_query(
                    insert_pattern_query,
                    [intention_id, pattern.strip(), 1.0],
                    fetch=False
                )
                patterns_inserted += 1
            except Exception as e:
                print(f"   ⚠️  Pattern ignoré: {e}")
        
        # 3. Insérer les réponses
        responses_inserted = 0
        if responses:
            insert_response_query = """
            INSERT INTO reponses_predefinies (intention_id, texte_reponse, priorite, active)
            VALUES (%s, %s, 1, TRUE)
            """  # ← CORRIGÉ ICI
            
            for response in responses:
                try:
                    db_config.execute_query(
                        insert_response_query,
                        [intention_id, response.strip()],
                        fetch=False
                    )
                    responses_inserted += 1
                except Exception as e:
                    print(f"   ⚠️  Réponse ignorée: {e}")
        
        print(f"   → {patterns_inserted} patterns, {responses_inserted} réponses")
        
        return True
    
    except Exception as e:
        print(f"❌ Erreur insertion {intent_name}: {e}")
        import traceback
        traceback.print_exc()
        return False

def load_all_intents(clear_existing=True):
    """Charger toutes les intentions depuis les fichiers JSON"""
    print("\n" + "="*70)
    print("📥 CHARGEMENT DES INTENTIONS EN BASE DE DONNÉES")
    print("="*70 + "\n")
    
    if not INTENTS_DIR.exists():
        print(f"❌ Dossier introuvable: {INTENTS_DIR}")
        print(f"   Chemin attendu: {INTENTS_DIR.absolute()}")
        return False
    
    # Lister tous les fichiers JSON
    json_files = list(INTENTS_DIR.glob("*.json"))
    
    if not json_files:
        print(f"❌ Aucun fichier JSON dans {INTENTS_DIR}")
        return False
    
    print(f"📂 {len(json_files)} fichier(s) JSON trouvé(s)")
    for f in sorted(json_files):
        print(f"   • {f.name}")
    
    # Supprimer les données existantes si demandé
    if clear_existing:
        print("\n⚠️  Supprimer toutes les intentions existantes ?")
        print("   Ceci effacera toutes les données actuelles en base.")
        print("   Tapez 'oui' pour continuer, ou Entrée pour annuler: ", end='')
        
        response = input().strip().lower()
        
        if response not in ['oui', 'yes', 'y', 'o']:
            print("✋ Opération annulée")
            return False
        
        if not clear_existing_data():
            return False
    
    # Charger chaque fichier
    print("📥 Chargement des intentions...\n")
    
    success_count = 0
    error_count = 0
    
    for filepath in sorted(json_files):
        print(f"📄 {filepath.name:<35} ", end='', flush=True)
        
        intent_data = load_intent_from_file(filepath)
        
        if intent_data:
            if insert_intention(intent_data):
                success_count += 1
                print("✅")
            else:
                error_count += 1
                print("❌")
        else:
            error_count += 1
            print("❌ (fichier invalide)")
    
    # Résumé
    print("\n" + "="*70)
    print(f"✅ Succès: {success_count} | ❌ Erreurs: {error_count}")
    print("="*70 + "\n")
    
    if success_count > 0:
        print("📊 Statistiques de la base:")
        stats_query = """
        SELECT 
            COUNT(DISTINCT i.intention_id) as nb_intentions,
            COUNT(DISTINCT p.pattern_id) as nb_patterns,
            COUNT(DISTINCT r.reponse_id) as nb_reponses
        FROM intentions i
        LEFT JOIN patterns_entrainement p ON i.intention_id = p.intention_id
        LEFT JOIN reponses_predefinies r ON i.intention_id = r.intention_id
        """  # ← CORRIGÉ ICI
        
        try:
            stats = db_config.execute_query(stats_query)
            if stats:
                print(f"   • Intentions: {stats[0]['nb_intentions']}")
                print(f"   • Patterns: {stats[0]['nb_patterns']}")
                print(f"   • Réponses: {stats[0]['nb_reponses']}")
        except Exception as e:
            print(f"   ⚠️  Impossible d'obtenir les stats: {e}")
        
        print("\n💡 Prochaines étapes:")
        print("   1. Entraîner le modèle:")
        print("      python scripts/train_model.py")
        print("   2. Vérifier le chargement:")
        print("      python scripts/load_intents.py --verify")
        print("   3. Redémarrer l'app:")
        print("      python app.py\n")
        
        return True
    
    return False

def verify_intents():
    """Vérifier les intentions chargées en base"""
    print("\n" + "="*70)
    print("🔍 VÉRIFICATION DES INTENTIONS EN BASE")
    print("="*70 + "\n")
    
    try:
        query = """
        SELECT 
            i.intention_id,
            i.nom_intention,
            i.active,
            COUNT(DISTINCT p.pattern_id) as nb_patterns,
            COUNT(DISTINCT r.reponse_id) as nb_reponses
        FROM intentions i
        LEFT JOIN patterns_entrainement p ON i.intention_id = p.intention_id
        LEFT JOIN reponses_predefinies r ON i.intention_id = r.intention_id
        GROUP BY i.intention_id, i.nom_intention, i.active
        ORDER BY i.nom_intention
        """  # ← CORRIGÉ ICI
        
        intents = db_config.execute_query(query)
        
        if not intents:
            print("❌ Aucune intention trouvée en base")
            print("\n💡 Pour charger les intentions:")
            print("   python scripts/load_intents.py\n")
            return False
        
        print(f"{'ID':<5} {'Intention':<30} {'Actif':<8} {'Patterns':<10} {'Réponses'}")
        print("-" * 70)
        
        for intent in intents:
            status = "✅" if intent['active'] else "❌"
            print(f"{intent['intention_id']:<5} {intent['nom_intention']:<30} "
                  f"{status:<8} {intent['nb_patterns']:<10} {intent['nb_reponses']}")
        
        print(f"\n📊 Total: {len(intents)} intention(s)")
        
        # Vérifier les intentions problématiques
        warnings = []
        for intent in intents:
            if intent['nb_patterns'] == 0:
                warnings.append(f"⚠️  {intent['nom_intention']}: Aucun pattern")
            if intent['nb_reponses'] == 0:
                warnings.append(f"⚠️  {intent['nom_intention']}: Aucune réponse")
        
        if warnings:
            print("\n⚠️  AVERTISSEMENTS:")
            for warning in warnings:
                print(f"   {warning}")
        else:
            print("\n✅ Toutes les intentions sont valides")
        
        print()
        return True
        
    except Exception as e:
        print(f"❌ Erreur lors de la vérification: {e}")
        import traceback
        traceback.print_exc()
        return False

def show_usage():
    """Afficher l'aide"""
    print("""
Usage: python scripts/load_intents.py [OPTIONS]

Options:
    (aucune)    Charger toutes les intentions depuis data/intents/
    --verify    Vérifier les intentions actuellement en base
    --help      Afficher cette aide

Exemples:
    python scripts/load_intents.py           # Charger les intentions
    python scripts/load_intents.py --verify  # Vérifier la base
    """)

def main():
    """Fonction principale"""
    if len(sys.argv) > 1:
        arg = sys.argv[1].lower()
        
        if arg in ['--verify', '-v']:
            success = verify_intents()
            sys.exit(0 if success else 1)
        
        elif arg in ['--help', '-h', 'help']:
            show_usage()
            sys.exit(0)
        
        else:
            print(f"❌ Option inconnue: {sys.argv[1]}")
            show_usage()
            sys.exit(1)
    else:
        success = load_all_intents()
        
        if success:
            print("🎉 Intentions chargées avec succès !\n")
            sys.exit(0)
        else:
            print("❌ Échec du chargement des intentions\n")
            sys.exit(1)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Opération interrompue par l'utilisateur")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Erreur fatale: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)