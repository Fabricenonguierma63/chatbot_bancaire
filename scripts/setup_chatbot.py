#!/usr/bin/env python3
"""
🤖 SCRIPT MASTER - Configuration complète du chatbot
Exécute toutes les étapes nécessaires dans le bon ordre
"""
import sys
import subprocess
import time
from pathlib import Path

class ChatbotSetup:
    """Classe pour gérer la configuration complète du chatbot"""
    
    def __init__(self):
        self.scripts_dir = Path("scripts")
        self.steps_completed = []
        self.steps_failed = []
    
    def print_header(self, title):
        """Afficher un en-tête formaté"""
        print("\n" + "="*70)
        print(f"  {title}")
        print("="*70 + "\n")
    
    def print_step(self, step_num, title, status="⏳"):
        """Afficher une étape"""
        print(f"{status} ÉTAPE {step_num}: {title}")
    
    def run_script(self, script_name, args=None):
        """Exécuter un script Python"""
        script_path = self.scripts_dir / script_name
        
        if not script_path.exists():
            print(f"❌ Script introuvable: {script_path}")
            return False
        
        cmd = [sys.executable, str(script_path)]
        if args:
            cmd.extend(args)
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=False,
                text=True,
                check=True
            )
            return result.returncode == 0
        except subprocess.CalledProcessError as e:
            print(f"❌ Erreur lors de l'exécution: {e}")
            return False
        except Exception as e:
            print(f"❌ Erreur inattendue: {e}")
            return False
    
    def step_check_files(self):
        """Étape 1: Vérifier les fichiers"""
        self.print_step(1, "Vérification des fichiers d'intentions")
        
        intents_dir = Path("data/intents")
        
        if not intents_dir.exists():
            print("❌ Dossier data/intents/ introuvable")
            return False
        
        json_files = list(intents_dir.glob("*.json"))
        
        if not json_files:
            print("❌ Aucun fichier JSON trouvé dans data/intents/")
            return False
        
        print(f"✅ {len(json_files)} fichier(s) JSON trouvé(s)")
        return True
    
    def step_remove_duplicates(self):
        """Étape 2: Supprimer les doublons"""
        self.print_step(2, "Détection et suppression des doublons")
        
        print("\n💡 Vérification des doublons...")
        
        # Appeler le script de détection
        result = self.run_script("remove_duplicates.py")
        
        if result:
            print("✅ Doublons traités")
        else:
            print("⚠️  Vérification des doublons passée (script non trouvé ou erreur)")
        
        return True  # Non bloquant
    
    def step_fix_intents(self):
        """Étape 3: Corriger les fichiers d'intentions"""
        self.print_step(3, "Correction des fichiers d'intentions")
        
        result = self.run_script("fix_intents.py")
        
        if result:
            print("✅ Fichiers corrigés")
            return True
        else:
            print("⚠️  Correction manuelle peut être nécessaire")
            return True  # Non bloquant
    
    def step_load_intents(self):
        """Étape 4: Charger les intentions en BDD"""
        self.print_step(4, "Chargement des intentions en base de données")
        
        result = self.run_script("load_intents.py")
        
        if result:
            print("✅ Intentions chargées en BDD")
            return True
        else:
            print("❌ Échec du chargement des intentions")
            return False
    
    def step_train_model(self):
        """Étape 5: Entraîner le modèle"""
        self.print_step(5, "Entraînement du modèle NLP")
        
        result = self.run_script("train_model.py")
        
        if result:
            print("✅ Modèle entraîné avec succès")
            return True
        else:
            print("❌ Échec de l'entraînement")
            return False
    
    def step_verify(self):
        """Étape 6: Vérification finale"""
        self.print_step(6, "Vérification finale")
        
        result = self.run_script("load_intents.py", ["--verify"])
        
        if result:
            print("✅ Vérification OK")
            return True
        else:
            print("⚠️  Vérification incomplète")
            return True  # Non bloquant
    
    def run_all(self):
        """Exécuter toutes les étapes"""
        self.print_header("🤖 CONFIGURATION COMPLÈTE DU CHATBOT")
        
        steps = [
            (1, "Vérification fichiers", self.step_check_files, True),
            (2, "Suppression doublons", self.step_remove_duplicates, False),
            (3, "Correction fichiers", self.step_fix_intents, False),
            (4, "Chargement BDD", self.step_load_intents, True),
            (5, "Entraînement modèle", self.step_train_model, True),
            (6, "Vérification finale", self.step_verify, False)
        ]
        
        print("📋 PLAN D'EXÉCUTION:")
        for num, title, _, critical in steps:
            crit_marker = "🔴" if critical else "🟡"
            print(f"   {crit_marker} Étape {num}: {title}")
        
        print("\n🔴 = Critique (échec = arrêt)")
        print("🟡 = Optionnel (échec = avertissement)\n")
        
        time.sleep(2)
        
        # Exécuter chaque étape
        for num, title, func, critical in steps:
            try:
                success = func()
                
                if success:
                    self.steps_completed.append(title)
                    self.print_step(num, title, "✅")
                else:
                    self.steps_failed.append(title)
                    self.print_step(num, title, "❌")
                    
                    if critical:
                        print(f"\n❌ ÉCHEC CRITIQUE à l'étape {num}")
                        print(f"   Impossible de continuer sans '{title}'")
                        return False
                
                time.sleep(1)
                
            except Exception as e:
                print(f"❌ Erreur inattendue à l'étape {num}: {e}")
                if critical:
                    return False
        
        # Résumé final
        self.print_summary()
        
        return len(self.steps_failed) == 0
    
    def print_summary(self):
        """Afficher le résumé final"""
        self.print_header("📊 RÉSUMÉ DE LA CONFIGURATION")
        
        print(f"✅ Étapes réussies: {len(self.steps_completed)}")
        for step in self.steps_completed:
            print(f"   • {step}")
        
        if self.steps_failed:
            print(f"\n❌ Étapes échouées: {len(self.steps_failed)}")
            for step in self.steps_failed:
                print(f"   • {step}")
        
        print("\n" + "="*70)
        
        if not self.steps_failed:
            print("🎉 CONFIGURATION TERMINÉE AVEC SUCCÈS !")
            print("="*70)
            print("\n✅ Le chatbot est prêt à être utilisé.\n")
            print("📝 Prochaines étapes:")
            print("   1. Démarrer l'application:")
            print("      python app.py")
            print("   2. Ouvrir votre navigateur:")
            print("      http://127.0.0.1:5000")
            print("   3. Tester le chatbot\n")
        else:
            print("⚠️  CONFIGURATION TERMINÉE AVEC AVERTISSEMENTS")
            print("="*70)
            print("\n⚠️  Certaines étapes ont échoué, mais le chatbot peut")
            print("   potentiellement fonctionner. Vérifiez les erreurs ci-dessus.\n")

def main():
    """Point d'entrée principal"""
    try:
        setup = ChatbotSetup()
        success = setup.run_all()
        
        sys.exit(0 if success else 1)
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Configuration interrompue par l'utilisateur")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Erreur fatale: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()