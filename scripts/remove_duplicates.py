#!/usr/bin/env python3
"""
Script pour détecter et supprimer les doublons dans les fichiers d'intentions
"""
import json
import os
from pathlib import Path
from collections import defaultdict
import hashlib

INTENTS_DIR = Path("data/intents")

def get_file_hash(filepath):
    """Calculer le hash MD5 d'un fichier"""
    with open(filepath, 'rb') as f:
        return hashlib.md5(f.read()).hexdigest()

def get_intent_signature(data):
    """Créer une signature unique pour une intention basée sur son contenu"""
    patterns = sorted(data.get('patterns', []))
    responses = sorted(data.get('responses', []))
    intent_name = data.get('intent', '')
    
    signature = f"{intent_name}|{len(patterns)}|{len(responses)}"
    return signature

def find_duplicates():
    """Trouver tous les doublons"""
    print("\n" + "="*70)
    print("🔍 DÉTECTION DES DOUBLONS")
    print("="*70 + "\n")
    
    if not INTENTS_DIR.exists():
        print(f"❌ Dossier introuvable : {INTENTS_DIR}")
        return
    
    # Dictionnaires pour tracker les doublons
    file_hashes = defaultdict(list)
    intent_names = defaultdict(list)
    intent_signatures = defaultdict(list)
    
    # Scanner tous les fichiers JSON
    json_files = list(INTENTS_DIR.glob("*.json"))
    
    if not json_files:
        print(f"❌ Aucun fichier JSON trouvé dans {INTENTS_DIR}")
        return
    
    print(f"📂 Analyse de {len(json_files)} fichier(s)...\n")
    
    for filepath in json_files:
        # Hash du fichier
        file_hash = get_file_hash(filepath)
        file_hashes[file_hash].append(filepath)
        
        # Charger le contenu
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            intent_name = data.get('intent', 'UNKNOWN')
            intent_names[intent_name].append(filepath)
            
            signature = get_intent_signature(data)
            intent_signatures[signature].append(filepath)
            
        except Exception as e:
            print(f"⚠️  Erreur lecture {filepath.name}: {e}")
    
    # Afficher les résultats
    duplicates_found = False
    
    # 1. Fichiers identiques (même contenu)
    print("📋 FICHIERS IDENTIQUES (même hash):")
    print("-" * 70)
    identical_groups = [files for files in file_hashes.values() if len(files) > 1]
    
    if identical_groups:
        duplicates_found = True
        for i, files in enumerate(identical_groups, 1):
            print(f"\n🔴 Groupe {i} - {len(files)} fichiers identiques:")
            for f in files:
                print(f"   • {f.name}")
            print(f"   💡 Action: Garder {files[0].name}, supprimer les autres")
    else:
        print("✅ Aucun fichier identique détecté\n")
    
    # 2. Intentions avec le même nom
    print("\n📋 INTENTIONS AVEC LE MÊME NOM:")
    print("-" * 70)
    duplicate_names = [files for intent, files in intent_names.items() 
                       if len(files) > 1]
    
    if duplicate_names:
        duplicates_found = True
        for files in duplicate_names:
            intent_name = None
            with open(files[0], 'r', encoding='utf-8') as f:
                intent_name = json.load(f).get('intent')
            
            print(f"\n🟡 Intention: '{intent_name}' - {len(files)} fichiers:")
            for f in files:
                print(f"   • {f.name}")
            print(f"   💡 Action: Fusionner ou garder le plus complet")
    else:
        print("✅ Aucune intention en doublon\n")
    
    # 3. Intentions similaires (même signature)
    print("\n📋 INTENTIONS SIMILAIRES (même structure):")
    print("-" * 70)
    similar_groups = [files for files in intent_signatures.values() 
                     if len(files) > 1]
    
    if similar_groups:
        duplicates_found = True
        for i, files in enumerate(similar_groups, 1):
            print(f"\n🟠 Groupe similaire {i} - {len(files)} fichiers:")
            for f in files:
                with open(f, 'r', encoding='utf-8') as file:
                    data = json.load(file)
                print(f"   • {f.name} - Intent: {data.get('intent')}")
            print(f"   💡 Action: Vérifier manuellement si fusion nécessaire")
    else:
        print("✅ Aucune intention similaire détectée\n")
    
    # Résumé
    print("\n" + "="*70)
    if duplicates_found:
        print("❌ DOUBLONS DÉTECTÉS")
        print("="*70)
        print("\n⚠️  Voulez-vous supprimer automatiquement les doublons ?")
        print("   Tapez 'oui' pour continuer, ou Entrée pour annuler: ", end='')
        
        response = input().strip().lower()
        
        if response in ['oui', 'yes', 'y', 'o']:
            remove_duplicates(identical_groups)
        else:
            print("\n✋ Opération annulée. Aucun fichier n'a été supprimé.")
    else:
        print("✅ AUCUN DOUBLON DÉTECTÉ")
        print("="*70)

def remove_duplicates(identical_groups):
    """Supprimer les fichiers en double (garde le premier de chaque groupe)"""
    print("\n" + "="*70)
    print("🗑️  SUPPRESSION DES DOUBLONS")
    print("="*70 + "\n")
    
    removed_count = 0
    
    for group in identical_groups:
        # Garder le premier fichier, supprimer les autres
        keep_file = group[0]
        remove_files = group[1:]
        
        print(f"📌 Conservation: {keep_file.name}")
        
        for filepath in remove_files:
            try:
                # Créer une sauvegarde avant suppression
                backup_path = filepath.with_suffix('.json.deleted')
                filepath.rename(backup_path)
                print(f"   🗑️  Supprimé: {filepath.name} → {backup_path.name}")
                removed_count += 1
            except Exception as e:
                print(f"   ❌ Erreur suppression {filepath.name}: {e}")
        
        print()
    
    print("="*70)
    print(f"✅ {removed_count} fichier(s) supprimé(s)")
    print("="*70)
    print("\n💡 Les fichiers supprimés sont renommés en .json.deleted")
    print("   Vous pouvez les restaurer si nécessaire.\n")

def list_all_intents():
    """Lister toutes les intentions disponibles"""
    print("\n" + "="*70)
    print("📚 LISTE DES INTENTIONS")
    print("="*70 + "\n")
    
    json_files = sorted(INTENTS_DIR.glob("*.json"))
    
    if not json_files:
        print("❌ Aucun fichier trouvé")
        return
    
    print(f"{'Fichier':<35} {'Intent':<25} {'Patterns':<10} {'Responses'}")
    print("-" * 70)
    
    for filepath in json_files:
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            intent = data.get('intent', 'N/A')
            patterns = len(data.get('patterns', []))
            responses = len(data.get('responses', []))
            
            print(f"{filepath.name:<35} {intent:<25} {patterns:<10} {responses}")
            
        except Exception as e:
            print(f"{filepath.name:<35} {'ERROR':<25} {'-':<10} {str(e)}")
    
    print()

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == '--list':
        list_all_intents()
    else:
        find_duplicates()
        print("\n💡 Pour voir la liste complète des intentions:")
        print("   python remove_duplicates.py --list\n")