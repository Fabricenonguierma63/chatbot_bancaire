#!/usr/bin/env python3
"""
Script pour corriger les clients existants sans password_hash
"""

import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.database import db_config
from werkzeug.security import generate_password_hash
from utils.logger import logger

def fix_clients_without_password():
    """Corriger les clients sans password_hash"""
    try:
        # Trouver les clients sans password
        query = """
            SELECT client_id, nom, prenom, email 
            FROM clients 
            WHERE password_hash IS NULL
        """
        
        clients = db_config.execute_query(query)
        
        if not clients:
            print("✅ Tous les clients ont un password_hash")
            return True
        
        print(f"\n⚠️  {len(clients)} client(s) sans password_hash trouvé(s):\n")
        
        for client in clients:
            print(f"  • {client['prenom']} {client['nom']} ({client['email']})")
        
        print("\n📋 Options:")
        print("  1. Définir un mot de passe temporaire pour tous (temp123)")
        print("  2. Supprimer ces clients")
        print("  3. Annuler")
        
        choice = input("\nChoisir une option (1/2/3): ").strip()
        
        if choice == '1':
            # Définir un mot de passe temporaire
            temp_password = 'temp123'
            password_hash = generate_password_hash(temp_password)
            
            for client in clients:
                update_query = """
                    UPDATE clients 
                    SET password_hash = %s 
                    WHERE client_id = %s
                """
                db_config.execute_query(
                    update_query, 
                    [password_hash, client['client_id']],
                    fetch=False
                )
                print(f"  ✅ {client['email']} - mot de passe: {temp_password}")
            
            print(f"\n✅ {len(clients)} client(s) mis à jour")
            print(f"   Mot de passe temporaire: {temp_password}")
            print(f"   ⚠️  Demandez aux utilisateurs de changer leur mot de passe!")
            return True
            
        elif choice == '2':
            # Supprimer les clients
            confirm = input(f"\n⚠️  Confirmer la suppression de {len(clients)} client(s) ? (oui/non): ").strip().lower()
            
            if confirm in ['oui', 'o', 'yes', 'y']:
                for client in clients:
                    # Supprimer les comptes bancaires d'abord
                    db_config.execute_query(
                        "DELETE FROM comptes_bancaires WHERE client_id = %s",
                        [client['client_id']],
                        fetch=False
                    )
                    # Supprimer le client
                    db_config.execute_query(
                        "DELETE FROM clients WHERE client_id = %s",
                        [client['client_id']],
                        fetch=False
                    )
                    print(f"  ✅ {client['email']} supprimé")
                
                print(f"\n✅ {len(clients)} client(s) supprimé(s)")
                return True
            else:
                print("❌ Suppression annulée")
                return False
        
        else:
            print("❌ Opération annulée")
            return False
            
    except Exception as e:
        logger.error(f"Erreur: {str(e)}", exc_info=True)
        print(f"❌ Erreur: {str(e)}")
        return False

def list_all_clients():
    """Lister tous les clients"""
    try:
        query = """
            SELECT 
                client_id,
                nom,
                prenom,
                email,
                CASE WHEN password_hash IS NULL THEN '❌ Manquant' ELSE '✅ OK' END as password_status,
                date_creation
            FROM clients
            ORDER BY client_id DESC
        """
        
        clients = db_config.execute_query(query)
        
        if not clients:
            print("\n📋 Aucun client dans la base de données")
            return
        
        print(f"\n📋 Liste des clients ({len(clients)}):")
        print("=" * 90)
        
        for client in clients:
            print(f"\nID: {client['client_id']}")
            print(f"Nom: {client['prenom']} {client['nom']}")
            print(f"Email: {client['email']}")
            print(f"Password: {client['password_status']}")
            print(f"Créé le: {client['date_creation']}")
        
        print("\n" + "=" * 90)
        
    except Exception as e:
        print(f"❌ Erreur: {str(e)}")

def main():
    """Fonction principale"""
    print("\n" + "="*70)
    print("🔧 CORRECTION DES CLIENTS - PASSWORD MANQUANT")
    print("="*70)
    
    if len(sys.argv) > 1:
        action = sys.argv[1]
        
        if action == 'list':
            list_all_clients()
            return 0
        elif action == 'fix':
            success = fix_clients_without_password()
            return 0 if success else 1
    
    # Menu interactif
    while True:
        print("\n📋 Menu:")
        print("  1. Lister tous les clients")
        print("  2. Corriger les clients sans password")
        print("  3. Quitter")
        
        choice = input("\nChoisir une option: ").strip()
        
        if choice == '1':
            list_all_clients()
        elif choice == '2':
            fix_clients_without_password()
        elif choice == '3':
            print("\n👋 Au revoir!")
            break
        else:
            print("❌ Choix invalide")
    
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\n👋 Arrêt...")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Erreur: {str(e)}")
        sys.exit(1)