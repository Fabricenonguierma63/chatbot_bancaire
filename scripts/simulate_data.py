# scripts/simulate_data.py
import random
from datetime import datetime, timedelta
import sys
import os

# Ajouter le répertoire racine au PYTHONPATH
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from config.database import db_config

# Données factices
NOMS = ["Kaboré", "Ouattara", "Sankara", "Traoré", "Zongo", "Diallo", "Koulibaly", "Sawadogo", "Ilboudo", "Kouyaté"]
PRENOMS = ["Amadou", "Fatou", "Ibrahim", "Aminata", "Yacouba", "Ramatou", "Ousmane", "Kadiatou", "Mamadou", "Aïcha"]
DOMAINES = ["gmail.com", "yahoo.fr", "hotmail.com", "orange.bf", "moov.bf"]
TYPES_COMPTE = ["courant", "epargne"]  # ✅ sans accent
TYPES_TRANSACTION = [
    ("virement", "credit"),
    ("salaire", "credit"),
    ("retrait", "debit"),
    ("achat", "debit"),
    ("facture", "debit"),
    ("mobile money", "debit")
]

def generer_client():
    prenom = random.choice(PRENOMS)
    nom = random.choice(NOMS)
    email = f"{prenom.lower()}.{nom.lower()}{random.randint(1,9999)}@{random.choice(DOMAINES)}"
    telephone = f"+226{random.randint(50000000, 79999999)}"
    date_naissance = datetime(1970, 1, 1) + timedelta(days=random.randint(15*365, 60*365))
    return (prenom, nom, email, telephone, date_naissance)

def generer_compte(client_id):
    numero = f"BF{''.join([str(random.randint(0,9)) for _ in range(16)])}"
    type_cpte = random.choice(TYPES_COMPTE)
    solde = round(random.uniform(50000, 5000000), 2)
    devise = "XOF"
    return (client_id, numero, type_cpte, solde, devise)

def generer_transactions(compte_id, nb=20):
    transactions = []
    for _ in range(nb):
        montant = round(random.uniform(5000, 500000), 2)
        description, type_tx = random.choice(TYPES_TRANSACTION)
        description = f"{description.capitalize()} {random.choice(['supermarché', 'carburant', 'loyer', 'facture eau'])}"
        date_tx = datetime.now() - timedelta(days=random.randint(0, 180))
        statut = "effectuee"
        score_fraude = 0.0
        if random.random() < 0.02:
            score_fraude = round(random.uniform(0.7, 1.0), 2)
        transactions.append((compte_id, montant, date_tx, score_fraude, type_tx, description, None, statut))
    return transactions

def main():
    print("🚀 Lancement de la simulation de données...")
    
    # 1. Clients
    clients = []
    for i in range(30):
        c = generer_client()
        query = """
        INSERT INTO clients (prenom, nom, email, telephone, date_naissance, actif)
        VALUES (%s, %s, %s, %s, %s, true) RETURNING client_id
        """
        result = db_config.execute_query(query, c, fetch=True)  # ✅ fetch=True pour RETURNING
        client_id = result[0]['client_id']
        clients.append(client_id)
        print(f"✅ Client {client_id} créé")
    
    # 2. Comptes
    comptes = []
    for client_id in clients:
        for _ in range(random.randint(1, 2)):
            cpt = generer_compte(client_id)
            query = """
            INSERT INTO comptes_bancaires (client_id, numero_compte, type_compte, solde, devise, statut)
            VALUES (%s, %s, %s, %s, %s, 'actif') RETURNING compte_id
            """
            result = db_config.execute_query(query, cpt, fetch=True)  # ✅ fetch=True
            compte_id = result[0]['compte_id']
            comptes.append(compte_id)
    
    # 3. Transactions
    for compte_id in comptes:
        txs = generer_transactions(compte_id, nb=random.randint(10, 30))
        for tx in txs:
            query = """
            INSERT INTO transactions (compte_id, montant, date_transaction, score_fraude,
                                     type_transaction, description, beneficiaire, statut)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """
            db_config.execute_query(query, tx, fetch=False)  # ❌ fetch=False pour INSERT
    
    # 4. Sessions + Messages + Feedback
    for client_id in clients[:10]:
        # Créer session
        session_data = (
            client_id,
            datetime.now(),
            "terminée",
            None,
            f"{''.join(random.choices('abcdef1234567890', k=32))}",
            "127.0.0.1",
            "Simulated"
        )
        query = """
        INSERT INTO sessions_conversation 
        (client_id, date_debut, statut, date_fin, session_token, ip_address, user_agent)
        VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING session_id
        """
        result = db_config.execute_query(query, session_data, fetch=True)
        session_id = result[0]['session_id']
        
        # Messages
        for intention, contenu in [
            ("salutation", "Bonjour"),
            ("consulter_solde", "Quel est mon solde ?"),
            ("historique_transactions", "Mes dernières transactions"),
            ("au_revoir", "Merci au revoir")
        ]:
            query_msg = """
            INSERT INTO messages (session_id, expediteur, contenu, intention_detectee, confiance_score)
            VALUES (%s, 'user', %s, %s, %s)
            """
            db_config.execute_query(query_msg, (session_id, contenu, intention, round(random.uniform(0.5, 0.9), 2)), fetch=False)
        
        # Feedback
        if random.random() > 0.3:
            query_fb = """
            INSERT INTO feedback_session (session_id, satisfaction_globale, facilite_utilisation, utilite)
            VALUES (%s, %s, %s, %s)
            """
            db_config.execute_query(query_fb, (
                session_id,
                random.randint(1, 5),
                random.randint(1, 5),
                random.randint(1, 5)
            ), fetch=False)
    
    print("🎉 Simulation terminée avec succès !")

if __name__ == "__main__":
    main()