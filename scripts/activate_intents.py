#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Script pour charger les intentions depuis les fichiers JSON vers PostgreSQL
À exécuter après avoir modifié les fichiers data/intents/*.json
"""

import json
import os
import sys
from pathlib import Path

# Ajouter le répertoire parent au path
current_dir = Path(__file__).parent.parent
sys.path.insert(0, str(current_dir))

from config.database import db_config

def charger_intentions_depuis_json():
    """Charger toutes les intentions depuis data/intents/ vers la DB"""
    
    print("\n" + "="*70)
    print("📥 CHARGEMENT DES INTENTIONS DANS POSTGRESQL")
    print("="*70 + "\n")
    
    intents_dir = current_dir / 'data' / 'intents'
    
    if not intents_dir.exists():
        print(f"❌ Répertoire intents non trouvé: {intents_dir}")
        return
    
    # 1. Nettoyer les anciennes données (ordre important à cause des FK)
    print("🧹 Nettoyage des anciennes données...")
    try:
        # Supprimer dans l'ordre : réponses -> patterns -> intentions
        db_config.execute_query("DELETE FROM reponses_predefinies", fetch=False)
        print("  ✅ Réponses supprimées")
        
        db_config.execute_query("DELETE FROM patterns_entrainement", fetch=False)
        print("  ✅ Patterns supprimés")
        
        # Ne pas supprimer intentions, juste les patterns associés
        print("✅ Nettoyage terminé")
    except Exception as e:
        print(f"⚠️ Erreur nettoyage: {e}")
    
    # 2. Charger chaque fichier JSON
    intentions_chargees = 0
    patterns_totaux = 0
    
    for json_file in intents_dir.glob('*.json'):
        try:
            print(f"\n📄 Traitement: {json_file.name}")
            
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Vérifier la structure
            if 'intent' not in data or 'patterns' not in data:
                print(f"  ⚠️ Structure invalide (manque 'intent' ou 'patterns')")
                continue
            
            intent_name = data['intent']
            patterns = data['patterns']
            responses = data.get('responses', [])
            
            # 🔧 FIX : Insérer l'intention SANS le paramètre active (bug formatage)
            query_intent = """
                INSERT INTO intentions (nom_intention, description)
                VALUES (%s, %s)
                ON CONFLICT (nom_intention) DO UPDATE 
                SET description = EXCLUDED.description
                RETURNING intention_id
            """
            
            result = db_config.execute_query(
                query_intent,
                [intent_name, f"Intention {intent_name}"]
            )
            
            if not result:
                print(f"  ❌ Échec insertion intention")
                continue
            
            intention_id = result[0]['intention_id']
            print(f"  ✅ Intention '{intent_name}' → ID {intention_id}")
            
            # Insérer les patterns
            query_pattern = """
                INSERT INTO patterns_entrainement (intention_id, texte_pattern, poids)
                VALUES (%s, %s, %s)
            """
            
            patterns_ajoutes = 0
            for pattern in patterns:
                try:
                    db_config.execute_query(
                        query_pattern,
                        [intention_id, pattern, 1.0],
                        fetch=False
                    )
                    patterns_ajoutes += 1
                except Exception as e:
                    print(f"  ⚠️ Erreur pattern: {e}")
            
            print(f"  ✅ {patterns_ajoutes}/{len(patterns)} patterns ajoutés")
            
            # Insérer les réponses (optionnel)
            if responses:
                query_response = """
                    INSERT INTO reponses_predefinies (intention_id, texte_reponse, priorite)
                    VALUES (%s, %s, %s)
                """
                
                for idx, response in enumerate(responses):
                    try:
                        db_config.execute_query(
                            query_response,
                            [intention_id, response, len(responses) - idx],
                            fetch=False
                        )
                    except Exception as e:
                        print(f"  ⚠️ Erreur réponse: {e}")
                
                print(f"  ✅ {len(responses)} réponses ajoutées")
            
            intentions_chargees += 1
            patterns_totaux += patterns_ajoutes
            
        except Exception as e:
            print(f"  ❌ Erreur fichier {json_file.name}: {e}")
    
    # 3. Recalculer les scores IDF
    print("\n🔨 Calcul des scores IDF...")
    try:
        db_config.call_function('calculer_idf_scores', [])
        print("✅ Scores IDF calculés")
    except Exception as e:
        print(f"⚠️ Erreur calcul IDF: {e}")
    
    # 4. Résumé
    print("\n" + "="*70)
    print("✅ CHARGEMENT TERMINÉ")
    print("="*70)
    print(f"📊 Intentions chargées: {intentions_chargees}")
    print(f"📝 Patterns totaux: {patterns_totaux}")
    
    # 5. Vérifier le résultat
    print("\n📊 Vérification...")
    try:
        query_check = """
            SELECT 
                i.nom_intention,
                COUNT(p.pattern_id) as nb_patterns
            FROM intentions i
            LEFT JOIN patterns_entrainement p ON i.intention_id = p.intention_id
            WHERE i.active = TRUE
            GROUP BY i.nom_intention
            ORDER BY i.nom_intention
        """
        
        result = db_config.execute_query(query_check)
        
        print("\n✅ Intentions en base de données:")
        total_patterns = 0
        for row in result:
            nb = row['nb_patterns']
            total_patterns += nb
            status = "✅" if nb > 0 else "⚠️"
            print(f"  {status} {row['nom_intention']}: {nb} patterns")
        
        print(f"\n📊 Total: {len(result)} intentions, {total_patterns} patterns")
        
    except Exception as e:
        print(f"⚠️ Erreur vérification: {e}")
    
    print("\n💡 Prochaine étape:")
    print("   Redémarrez l'application: python app.py")
    print("="*70 + "\n")

if __name__ == '__main__':
    charger_intentions_depuis_json()