# repositories/chatbot_repository.py - VERSION ADAPTÉE À LA STRUCTURE DB RÉELLE
from models.database_models import *
from config.database import db_config
import json

class ChatbotRepository:
    """Repository pour toutes les opérations du chatbot"""
    
    def creer_nouvelle_conversation(self, client_id=None, ip_address=None, user_agent=None):
        """Créer une nouvelle conversation"""
        session_token = Session.create(client_id, ip_address, user_agent)
        return {
            'session_token': session_token,
            'created_at': datetime.now().isoformat()
        }
    
    def get_session(self, session_token):
        """
        🔧 CORRECTION CRITIQUE : Récupérer session même si 'transférée'
        """
        query = """
        SELECT 
            session_id,
            session_token,
            client_id,
            date_debut,
            statut
        FROM sessions_conversation
        WHERE session_token = %s
        AND statut NOT IN ('terminée', 'terminee', 'fermee', 'fermée')
        """
        result = db_config.execute_query(query, [session_token])
        return result[0] if result else None
    
    def traiter_intention_fraude(self, session_id, client_id, message_texte, entites):
        """
        🆕 Traitement spécifique pour les signalements de fraude
        ADAPTÉ à la structure réelle de alertes_fraude (transaction_id, score_fraude, statut)
        """
        if not client_id:
            return {
                'reponse': "Pour signaler une fraude, veuillez vous identifier.",
                'intention': 'signaler_fraude',
                'confiance': 1.0,
                'alerte_creee': False
            }
        
        # Extraire les informations de contexte
        montant_suspect = entites.get('montant')
        type_fraude = entites.get('type_fraude', 'non_specifie')
        
        # Récupérer le compte du client
        comptes = Compte.get_infos(client_id)
        if not comptes:
            return {
                'reponse': "Erreur: Aucun compte trouvé.",
                'intention': 'signaler_fraude',
                'confiance': 1.0,
                'alerte_creee': False
            }
        
        compte = comptes[0]
        compte_id = compte.get('id') or compte.get('compte_id')
        
        # 🔍 Chercher une transaction suspecte récente (si montant fourni)
        transaction_id = None
        if montant_suspect:
            try:
                query_tx = """
                SELECT transaction_id 
                FROM transactions 
                WHERE compte_id = %s 
                AND ABS(montant - %s) < 10
                AND date_transaction >= NOW() - INTERVAL '7 days'
                ORDER BY date_transaction DESC
                LIMIT 1
                """
                result_tx = db_config.execute_query(query_tx, [compte_id, montant_suspect])
                if result_tx:
                    transaction_id = result_tx[0]['transaction_id']
            except Exception as e:
                print(f"⚠️ Impossible de trouver la transaction: {e}")
        
        # Créer une alerte fraude ADAPTÉE à votre structure
        try:
            # Score de fraude basé sur le type et contexte
            score_fraude = self._calculer_score_fraude(type_fraude, montant_suspect)
            
            commentaire = f"Signalement via chatbot - Type: {type_fraude} - Message: {message_texte}"
            
            alerte_query = """
            INSERT INTO alertes_fraude 
            (transaction_id, score_fraude, statut, commentaire, date_alerte)
            VALUES (%s, %s, 'nouvelle', %s, NOW())
            RETURNING alerte_id
            """
            
            result = db_config.execute_query(
                alerte_query,
                [transaction_id, score_fraude, commentaire],
                fetch=True
            )
            
            alerte_id = result[0]['alerte_id'] if result else None
            
            # Créer une escalation urgente
            priorite = 'urgente' if score_fraude >= 0.8 else 'haute'
            
            escalation_query = """
            INSERT INTO escalations 
            (session_id, motif, priorite, statut, date_escalade)
            VALUES (%s, %s, %s, 'en_attente', NOW())
            RETURNING escalation_id
            """
            
            db_config.execute_query(
                escalation_query,
                [session_id, f'Fraude signalée: {type_fraude} (Alerte #{alerte_id})', priorite],
                fetch=False
            )
            
            # Bloquer temporairement les cartes si nécessaire
            cartes_bloquees = 0
            if type_fraude in ['carte_perdue', 'carte_volee', 'transaction_non_autorisee']:
                cartes = Carte.get_by_compte(compte_id)
                for carte in cartes:
                    if carte['statut'] == 'active':
                        Carte.bloquer(carte['numero_carte'], f'Blocage préventif - Alerte #{alerte_id}')
                        cartes_bloquees += 1
                
                reponse = f"🚨 ALERTE FRAUDE ENREGISTRÉE\n\n"
                reponse += f"📋 Référence alerte: #{alerte_id}\n"
                reponse += f"⚠️ Niveau de risque: {score_fraude*100:.0f}%\n\n"
                reponse += "✅ Actions immédiates prises:\n"
                reponse += f"- {cartes_bloquees} carte(s) bloquée(s) préventivement\n"
                reponse += "- Alerte transmise au service sécurité\n"
                reponse += f"- Escalade {priorite} créée\n"
                reponse += "- Un conseiller vous contactera sous 15 minutes\n\n"
                reponse += "⚠️ RAPPEL SÉCURITÉ:\n"
                reponse += "• Ne partagez JAMAIS vos codes PIN/OTP\n"
                reponse += "• Notre banque ne demande jamais vos identifiants par téléphone\n\n"
                reponse += "Restez en ligne, un conseiller arrive..."
            else:
                reponse = f"🚨 ALERTE FRAUDE ENREGISTRÉE\n\n"
                reponse += f"📋 Référence alerte: #{alerte_id}\n"
                reponse += f"⚠️ Niveau de risque: {score_fraude*100:.0f}%\n\n"
                reponse += "✅ Votre signalement a été pris en compte.\n"
                reponse += "Un conseiller spécialisé va vous contacter sous 15 minutes.\n"
                reponse += "Votre sécurité est notre priorité absolue."
            
            # Enregistrer la réponse
            Message.create(
                session_id,
                'bot',
                reponse,
                'signaler_fraude',
                json.dumps({
                    'alerte_id': alerte_id, 
                    'type_fraude': type_fraude,
                    'score_fraude': float(score_fraude),
                    'transaction_id': transaction_id
                }),
                1.0
            )
            
            return {
                'reponse': reponse,
                'intention': 'signaler_fraude',
                'confiance': 1.0,
                'alerte_creee': True,
                'alerte_id': alerte_id,
                'score_fraude': float(score_fraude)
            }
            
        except Exception as e:
            print(f"❌ Erreur création alerte fraude: {e}")
            import traceback
            traceback.print_exc()
            
            # Réponse de secours
            reponse = "⚠️ Votre signalement a été enregistré. Un conseiller va vous contacter immédiatement."
            Message.create(session_id, 'bot', reponse, 'signaler_fraude', None, 1.0)
            
            return {
                'reponse': reponse,
                'intention': 'signaler_fraude',
                'confiance': 1.0,
                'alerte_creee': False
            }
    
    def _calculer_score_fraude(self, type_fraude, montant_suspect):
        """
        Calculer un score de fraude entre 0 et 1 basé sur le contexte
        """
        scores_base = {
            'carte_volee': 0.95,
            'carte_perdue': 0.85,
            'transaction_non_autorisee': 0.90,
            'phishing': 0.80,
            'non_specifie': 0.70
        }
        
        score = scores_base.get(type_fraude, 0.70)
        
        # Ajuster selon le montant (si très élevé, augmenter le score)
        if montant_suspect:
            if montant_suspect > 1000000:  # > 1M FCFA
                score = min(1.0, score + 0.05)
            elif montant_suspect > 500000:  # > 500k FCFA
                score = min(1.0, score + 0.03)
        
        return round(score, 2)
    
    def traiter_message_utilisateur(self, session_token, message_texte, intention=None, 
                                   entites=None, confiance=0.0, client_id=None):
        """
        Traiter un message utilisateur complet - VERSION AVEC FRAUDE
        """
        # ✅ FIX CRITIQUE : Récupérer la session via get_session()
        session = self.get_session(session_token)
        
        if not session:
            raise ValueError("Session invalide ou expirée")
        
        session_id = session['session_id']
        
        # Utiliser le client_id de la session si non fourni
        if not client_id:
            client_id = session.get('client_id')
        
        # 2. Enregistrer le message utilisateur
        Message.create(session_id, 'user', message_texte)
        
        # 3. Si pas d'intention fournie, la détecter
        if not intention:
            intentions = Intention.detecter(message_texte)
            
            if not intentions or len(intentions) == 0:
                # Intention non reconnue
                reponse = self._reponse_incomprise()
                Message.create(session_id, 'bot', reponse, None, None, 0.0)
                return {'reponse': reponse, 'confiance': 0.0}
            
            # Prendre l'intention avec le plus haut score
            intention_principale = intentions[0]
            intention = intention_principale['intention']
            confiance = float(intention_principale['confiance'])
        
        # 4. Si pas d'entités fournies, les extraire
        if entites is None:
            entites = self._extraire_entites(message_texte)
        
        # 🆕 TRAITEMENT SPÉCIAL POUR LA FRAUDE
        if intention == 'signaler_fraude':
            return self.traiter_intention_fraude(session_id, client_id, message_texte, entites)
        
        # 5. Générer la réponse (pour les autres intentions)
        reponse = self._generer_reponse(
            intention, 
            entites, 
            client_id, 
            session_id
        )
        
        # 6. Enregistrer la réponse du bot + récupérer message_id
        message_bot = Message.create(
            session_id, 
            'bot', 
            reponse, 
            intention, 
            json.dumps(entites) if entites else None,
            confiance
        )
        
        # ✅ IMPORTANT : Retourner le message_id pour le feedback
        return {
            'reponse': reponse,
            'intention': intention,
            'confiance': confiance,
            'entites': entites,
            'message_id': message_bot.get('message_id') if isinstance(message_bot, dict) else None
        }
    
    def _extraire_entites(self, texte):
        """Extraire les entités nommées du texte"""
        entites = {}
        
        # Détection de montant
        import re
        montant_match = re.search(r'(\d+(?:\s?\d+)*)\s*(?:FCFA|francs?|F|CFA)', texte, re.IGNORECASE)
        if montant_match:
            montant_str = montant_match.group(1).replace(' ', '')
            entites['montant'] = float(montant_str)
        
        # Détection de type de fraude
        mots_cles_fraude = {
            'carte_perdue': ['perdu', 'perdue', 'égarer', 'égarée', 'introuvable'],
            'carte_volee': ['volé', 'volée', 'vol', 'voleur', 'dérobé', 'dérobée'],
            'transaction_non_autorisee': ['non autorisé', 'pas autorisé', 'frauduleuse', 'suspecte', 'inconnue', 'pas fait'],
            'phishing': ['email suspect', 'sms suspect', 'arnaque', 'phishing', 'hameçonnage', 'faux message']
        }
        
        texte_lower = texte.lower()
        for type_fraude, mots_cles in mots_cles_fraude.items():
            if any(mot in texte_lower for mot in mots_cles):
                entites['type_fraude'] = type_fraude
                break
        
        return entites
    
    def _generer_reponse(self, intention, entites, client_id, session_id):
        """Générer une réponse basée sur l'intention"""
        
        # Dictionnaire de routage pour les intentions prédéfinies
        intention_handlers = {
            'salutation': lambda: self._reponse_salutation(client_id),
            'consulter_solde': lambda: self._reponse_solde(client_id),
            'historique_transactions': lambda: self._reponse_historique(client_id, entites),
            'bloquer_carte': lambda: self._reponse_bloquer_carte(client_id, entites),
            'virement': lambda: self._reponse_virement(client_id, entites),
            'signaler_fraude': lambda: self._reponse_fraude(client_id, entites),
            'contacter_conseiller': lambda: self._escalader_vers_conseiller(session_id),
            'au_revoir': lambda: "Au revoir ! N'hésitez pas à revenir si vous avez besoin d'aide. Bonne journée !"
        }
        
        if intention in intention_handlers:
            return intention_handlers[intention]()
        
        return self._reponse_intention_personnalisee(intention)
    
    def _reponse_salutation(self, client_id):
        """Générer une réponse de salutation"""
        if client_id:
            query = "SELECT prenom FROM clients WHERE client_id = %s"
            result = db_config.execute_query(query, [client_id])
            prenom = result[0]['prenom'] if result else "cher client"
            return f"Bonjour {prenom} ! Je suis votre assistant bancaire virtuel. Comment puis-je vous aider aujourd'hui ?"
        return "Bonjour ! Je suis votre assistant bancaire virtuel. Comment puis-je vous aider aujourd'hui ?"
    
    def _reponse_intention_personnalisee(self, intention):
        """Rechercher une réponse personnalisée dans la base de données"""
        try:
            query = "SELECT intention_id FROM intentions WHERE nom_intention = %s"
            result = db_config.execute_query(query, [intention])
            
            if result:
                intention_id = result[0]['intention_id']
                reponse_db = Intention.get_reponse(intention_id)
                if reponse_db:
                    return reponse_db['texte_reponse']
        except Exception:
            pass
        
        return self._reponse_incomprise()
    
    def _reponse_solde(self, client_id):
        """Générer une réponse pour la consultation de solde"""
        if not client_id:
            return "Pour consulter votre solde, veuillez vous identifier."
        
        comptes = Compte.get_infos(client_id)
        if not comptes or len(comptes) == 0:
            return "Aucun compte trouvé pour votre profil."
        
        compte = comptes[0]
        
        if 'solde' not in compte or 'devise' not in compte:
            return "Erreur lors de la récupération de votre solde."
        
        return f"Votre solde actuel est de {compte['solde']:,.0f} {compte['devise']}. "\
               f"Votre compte {compte.get('numero_compte', 'XXX')} est {compte.get('statut', 'actif')}."
    
    def _reponse_historique(self, client_id, entites):
        """Générer une réponse pour l'historique des transactions"""
        if not client_id:
            return "Pour consulter votre historique, veuillez vous identifier."
        
        comptes = Compte.get_infos(client_id)
        if not comptes:
            return "Aucun compte trouvé."
        
        compte = comptes[0]
        compte_id = compte.get('id') or compte.get('compte_id')
        
        if not compte_id:
            return "Erreur: Structure de données incorrecte."
        
        transactions = Transaction.get_historique(compte_id, limite=5)
        
        if not transactions or len(transactions) == 0:
            return "Aucune transaction trouvée sur votre compte."
        
        reponse = "Voici vos dernières transactions :\n\n"
        for t in transactions:
            date_str = t['date_transaction'].strftime('%d/%m/%Y %H:%M')
            reponse += f"- {date_str} : {t['type_transaction']} de {t['montant']:,.0f} FCFA"
            if t['description']:
                reponse += f" ({t['description']})"
            reponse += "\n"
        
        return reponse
    
    def _reponse_bloquer_carte(self, client_id, entites):
        """Générer une réponse pour le blocage de carte"""
        if not client_id:
            return "Pour bloquer votre carte, veuillez vous identifier."
        
        comptes = Compte.get_infos(client_id)
        if not comptes:
            return "Aucun compte trouvé."
        
        compte = comptes[0]
        compte_id = compte.get('id') or compte.get('compte_id')
        
        if not compte_id:
            return "Erreur: Structure de données incorrecte."
        
        cartes = Carte.get_by_compte(compte_id)
        
        if not cartes or len(cartes) == 0:
            return "Aucune carte active trouvée sur votre compte."
        
        if len(cartes) == 1:
            carte = cartes[0]
            if carte['statut'] == 'bloquée':
                return f"Votre carte se terminant par {carte['numero_carte'][-4:]} est déjà bloquée."
            
            result = Carte.bloquer(carte['numero_carte'], 'Demande via chatbot')
            result_json = json.loads(result) if isinstance(result, str) else result
            
            if result_json.get('succes'):
                return f"Votre carte se terminant par {carte['numero_carte'][-4:]} a été bloquée avec succès."
            else:
                return "Une erreur s'est produite. Veuillez contacter un conseiller."
        
        reponse = "Vous avez plusieurs cartes. Laquelle souhaitez-vous bloquer ?\n"
        for carte in cartes:
            reponse += f"- Carte {carte['type_carte']} se terminant par {carte['numero_carte'][-4:]} ({carte['statut']})\n"
        
        return reponse
    
    def _reponse_virement(self, client_id, entites):
        """Générer une réponse pour un virement"""
        if not client_id:
            return "Pour effectuer un virement, veuillez vous identifier."
        
        montant = entites.get('montant')
        compte_dest = entites.get('compte_destination')
        
        if not montant or not compte_dest:
            return "Pour effectuer un virement, j'ai besoin du montant et du numéro de compte bénéficiaire."
        
        comptes = Compte.get_infos(client_id)
        if not comptes:
            return "Aucun compte trouvé."
        
        compte = comptes[0]
        compte_id = compte.get('id') or compte.get('compte_id')
        
        if not compte_id:
            return "Erreur: Structure de données incorrecte."
        
        result = Transaction.effectuer_virement(
            compte_id, 
            compte_dest, 
            montant, 
            "Virement via chatbot"
        )
        
        result_json = json.loads(result) if isinstance(result, str) else result
        
        if result_json.get('succes'):
            return f"Virement de {montant:,.0f} FCFA effectué avec succès."
        else:
            return f"Le virement n'a pas pu être effectué : {result_json.get('message', 'Erreur inconnue')}"
    
    def _reponse_fraude(self, client_id, entites):
        """Générer une réponse pour un signalement de fraude (méthode de fallback)"""
        if not client_id:
            return "Pour signaler une fraude, veuillez vous identifier."
        
        return "Je comprends votre inquiétude. Un conseiller spécialisé va vous contacter dans les 2 minutes."
    
    def _escalader_vers_conseiller(self, session_id):
        """
        🔧 CORRECTION : Marquer comme 'transférée'
        """
        query = """
        UPDATE sessions_conversation 
        SET statut = 'transférée'
        WHERE session_id = %s
        """
        db_config.execute_query(query, [session_id], fetch=False)
        
        # Créer une escalation
        try:
            escalation_query = """
            INSERT INTO escalations (session_id, motif, priorite, statut, date_escalade)
            VALUES (%s, 'Demande conseiller via chatbot', 'moyenne', 'en_attente', NOW())
            """
            db_config.execute_query(escalation_query, [session_id], fetch=False)
        except Exception as e:
            print(f"⚠️ Impossible de créer escalation: {e}")
        
        return "Je vais transférer votre demande à un conseiller. Vous pouvez continuer à m'écrire en attendant."
    
    def _reponse_incomprise(self):
        """Réponse par défaut quand l'intention n'est pas comprise"""
        return "Je ne suis pas sûr de comprendre votre demande. Voici ce que je peux faire :\n"\
               "- Consulter votre solde\n"\
               "- Voir l'historique de vos transactions\n"\
               "- Effectuer un virement\n"\
               "- Bloquer une carte\n"\
               "- Signaler une fraude"
    
    def fermer_session(self, session_token):
        """
        🆕 Fermer une session proprement
        """
        query = """
        UPDATE sessions_conversation
        SET statut = 'terminée', date_fin = NOW()
        WHERE session_token = %s 
        AND statut NOT IN ('terminée', 'terminee', 'fermee', 'fermée')
        """
        db_config.execute_query(query, [session_token], fetch=False)
        return True