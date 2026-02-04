#!/usr/bin/env python3
"""
Script de correction des fichiers d'intentions
Corrige les responses vides et enrichit les patterns
"""
import json
import os
from pathlib import Path

# Chemin vers le dossier des intents
INTENTS_DIR = Path("data/intents")

# Corrections à appliquer
CORRECTIONS = {
    "historique_transactions.json": {
        "responses": [
            "Voici vos dernières transactions sur votre compte :\n\n{transactions}\n\nSouhaitez-vous plus de détails sur une transaction spécifique ?",
            "Voici l'historique de vos opérations récentes :\n\n{transactions}\n\nVous pouvez me demander des précisions sur n'importe quelle transaction.",
            "J'ai consulté votre historique. Voici vos dernières opérations :\n\n{transactions}\n\nY a-t-il une transaction que vous souhaitez vérifier ?",
            "Voici le relevé de vos transactions récentes :\n\n{transactions}\n\nDites-moi si vous avez des questions sur une opération.",
            "Voici l'activité récente de votre compte :\n\n{transactions}\n\nJe peux vous donner plus de détails si nécessaire."
        ]
    },
    "virement.json": {
        "responses": [
            "Pour effectuer un virement, j'ai besoin de quelques informations :\n\n1. Le montant à transférer\n2. Le numéro de compte du bénéficiaire\n3. Une description (optionnelle)\n\nPouvez-vous me donner ces informations ?",
            "Très bien ! Pour procéder au virement, merci de me préciser :\n\n• Quel montant souhaitez-vous transférer ?\n• Vers quel compte bénéficiaire ?\n• Un motif pour le virement ?",
            "Je peux vous aider à faire un virement. J'ai besoin de :\n\n→ Montant à virer\n→ Numéro de compte destination\n→ Description du virement\n\nQuelle est la première information ?",
            "D'accord, préparons votre virement ! Pour cela, merci de m'indiquer :\n\n1️⃣ Combien voulez-vous transférer ?\n2️⃣ À quel bénéficiaire (numéro de compte) ?\n3️⃣ Pour quel motif ?",
            "Je vais vous guider pour votre virement. Commençons :\n\n• Montant : combien souhaitez-vous envoyer ?\n• Bénéficiaire : vers quel compte ?\n• Description : quel est le motif ?\n\nQuelle information voulez-vous me donner en premier ?"
        ]
    },
    "salutations.json": {
        "additional_patterns": [
            "allo", "allô", "ouais", "oui bonjour", "euh bonjour", 
            "bon", "ok bonjour", "alors bonjour"
        ],
        "additional_responses": [
            "Coucou ! 👋 Je suis là pour vous aider. Que puis-je faire pour vous ?",
            "Hey ! Prêt à vous assister. Que désirez-vous ?"
        ]
    },
    "au_revoir.json": {
        "additional_patterns": [
            "slt", "bai", "by", "bey", "ba", "stop", "fin", 
            "oki", "okey", "d'accord merci", "dac merci", "dac", "d'ac"
        ]
    }
}

def backup_file(filepath):
    """Créer une sauvegarde du fichier original"""
    backup_path = filepath.with_suffix('.json.backup')
    if not backup_path.exists():
        import shutil
        shutil.copy2(filepath, backup_path)
        print(f"✅ Sauvegarde créée : {backup_path}")

def load_intent_file(filepath):
    """Charger un fichier d'intention"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"❌ Fichier non trouvé : {filepath}")
        return None
    except json.JSONDecodeError as e:
        print(f"❌ Erreur JSON dans {filepath}: {e}")
        return None

def save_intent_file(filepath, data):
    """Sauvegarder un fichier d'intention"""
    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"✅ Fichier sauvegardé : {filepath}")
        return True
    except Exception as e:
        print(f"❌ Erreur sauvegarde {filepath}: {e}")
        return False

def apply_corrections():
    """Appliquer toutes les corrections"""
    print("\n" + "="*60)
    print("🔧 CORRECTION DES FICHIERS D'INTENTIONS")
    print("="*60 + "\n")
    
    if not INTENTS_DIR.exists():
        print(f"❌ Dossier introuvable : {INTENTS_DIR}")
        print("Assurez-vous d'exécuter ce script depuis la racine du projet.")
        return
    
    corrections_applied = 0
    
    for filename, corrections in CORRECTIONS.items():
        filepath = INTENTS_DIR / filename
        
        print(f"\n📄 Traitement de {filename}...")
        
        # Charger le fichier
        data = load_intent_file(filepath)
        if not data:
            continue
        
        # Créer une sauvegarde
        backup_file(filepath)
        
        # Appliquer les corrections
        modified = False
        
        # 1. Corriger les responses vides
        if "responses" in corrections:
            if not data.get("responses") or len(data["responses"]) == 0:
                data["responses"] = corrections["responses"]
                print(f"   ✅ Responses ajoutées ({len(corrections['responses'])} réponses)")
                modified = True
        
        # 2. Ajouter des patterns supplémentaires
        if "additional_patterns" in corrections:
            original_count = len(data.get("patterns", []))
            existing_patterns = set(data.get("patterns", []))
            new_patterns = [p for p in corrections["additional_patterns"] 
                          if p not in existing_patterns]
            
            if new_patterns:
                data["patterns"] = data.get("patterns", []) + new_patterns
                print(f"   ✅ {len(new_patterns)} nouveaux patterns ajoutés "
                      f"({original_count} → {len(data['patterns'])})")
                modified = True
        
        # 3. Ajouter des responses supplémentaires
        if "additional_responses" in corrections:
            original_count = len(data.get("responses", []))
            data["responses"] = data.get("responses", []) + corrections["additional_responses"]
            print(f"   ✅ Responses enrichies "
                  f"({original_count} → {len(data['responses'])})")
            modified = True
        
        # Sauvegarder si modifié
        if modified:
            if save_intent_file(filepath, data):
                corrections_applied += 1
        else:
            print(f"   ℹ️  Aucune modification nécessaire")
    
    print("\n" + "="*60)
    print(f"✅ TERMINÉ : {corrections_applied} fichier(s) corrigé(s)")
    print("="*60)
    
    # Instructions pour réentraîner
    print("\n📋 PROCHAINES ÉTAPES :\n")
    print("1. Vérifiez les fichiers modifiés dans data/intents/")
    print("2. Rechargez les intentions dans la base de données :")
    print("   python scripts/load_intents.py")
    print("3. Réentraînez le modèle NLP :")
    print("   python scripts/train_model.py")
    print("4. Redémarrez l'application :")
    print("   python app.py\n")

if __name__ == "__main__":
    apply_corrections()