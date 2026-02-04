"""Script pour insérer des données de test"""
import os
import sys
import random
from datetime import datetime, timedelta

# IMPORTANT : Ajouter le répertoire parent AVANT les imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Maintenant importer la config
from config.database import db_config


def seed_clients():
    """Insérer des clients de test"""
    clients = [
        ('Ouedraogo', 'Jean', 'jean.ouedraogo@email.bf', '+22670123456', '1985-03-15'),
        ('Sawadogo', 'Marie', 'marie.sawadogo@email.bf', '+22670234567', '1990-07-22'),
        ('Traore', 'Amadou', 'amadou.traore@email.bf', '+22670345678', '1988-11-30'),
        ('Kaboré', 'Fatimata', 'fatimata.kabore@email.bf', '+22670456789', '1992-05-18'),
        ('Compaoré', 'Ibrahim', 'ibrahim.compaore@email.bf', '+22670567890', '1987-09-25'),
    ]
    
    for nom, prenom, email, tel, date_naissance in clients:
        query = """
        INSERT INTO clients (nom, prenom, email, telephone, date_naissance)
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT (email) DO NOTHING
        """
        db_config.execute_query(query, [nom, prenom, email, tel, date_naissance], fetch=False)
    
    print("✅ Clients insérés")

def seed_comptes():
    """Insérer des comptes bancaires"""
    query_clients = "SELECT client_id FROM clients"
    clients = db_config.execute_query(query_clients)
    
    for client in clients:
        # Créer un compte courant
        numero_compte = f"BF{random.randint(10000000, 99999999):08d}{random.randint(100000, 999999):06d}"
        solde = random.uniform(50000, 5000000)
        
        query = """
        INSERT INTO comptes_bancaires (client_id, numero_compte, type_compte, solde)
        VALUES (%s, %s, 'courant', %s)
        ON CONFLICT (numero_compte) DO NOTHING
        """
        db_config.execute_query(query, [client['client_id'], numero_compte, solde], fetch=False)
    
    print("✅ Comptes insérés")

def seed_transactions():
    """Insérer des transactions de test"""
    query_comptes = "SELECT compte_id FROM comptes_bancaires LIMIT 5"
    comptes = db_config.execute_query(query_comptes)
    
    types_transaction = ['debit', 'credit', 'virement']
    descriptions = [
        'Achat supermarché',
        'Retrait DAB',
        'Virement salaire',
        'Paiement facture eau',
        'Transfert mobile money',
        'Achat carburant',
        'Paiement loyer'
    ]
    
    for compte in comptes:
        # Créer 10-20 transactions par compte
        nb_transactions = random.randint(10, 20)
        
        for _ in range(nb_transactions):
            type_trans = random.choice(types_transaction)
            montant = random.uniform(5000, 500000)
            date_trans = datetime.now() - timedelta(days=random.randint(1, 90))
            description = random.choice(descriptions)
            
            query = """
            INSERT INTO transactions 
            (compte_id, type_transaction, montant, date_transaction, description, statut)
            VALUES (%s, %s, %s, %s, %s, 'validé')
            """
            db_config.execute_query(
                query, 
                [compte['compte_id'], type_trans, montant, date_trans, description],
                fetch=False
            )
    
    print("✅ Transactions insérées")

def seed_cartes():
    """Insérer des cartes bancaires"""
    query_comptes = "SELECT compte_id FROM comptes_bancaires"
    comptes = db_config.execute_query(query_comptes)
    
    for compte in comptes:
        numero_carte = f"{random.randint(4000, 4999)}{random.randint(1000, 9999):04d}{random.randint(1000, 9999):04d}{random.randint(1000, 9999):04d}"
        cvv = f"{random.randint(100, 999):03d}"  # Générer un CVV à 3 chiffres
        date_exp = datetime.now() + timedelta(days=random.randint(365, 1095))
        
        query = """
        INSERT INTO cartes_bancaires 
        (compte_id, numero_carte, cvv, type_carte, date_expiration, statut)
        VALUES (%s, %s, %s, 'debit', %s, 'active')
        """
        db_config.execute_query(
            query, 
            [compte['compte_id'], numero_carte, cvv, date_exp.date()],
            fetch=False
        )
    
    print("✅ Cartes insérées")

if __name__ == '__main__':
    print("🌱 Début du seeding...")
    try:
        seed_clients()
        seed_comptes()
        seed_transactions()
        seed_cartes()
        print("✨ Seeding terminé!")
    except Exception as e:
        print(f"❌ Erreur lors du seeding: {str(e)}")
        sys.exit(1)