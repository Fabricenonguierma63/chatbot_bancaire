# services/chat_service.py - VERSION SANS DOUBLONS
from repositories.chatbot_repository import ChatbotRepository
from nlp.nlp_engine import NLPEngine
from utils.logger import logger

class ChatService:
    """Service pour gérer la logique métier du chatbot"""
    
    def __init__(self):
        self.repository = ChatbotRepository()
        self.nlp_engine = NLPEngine()
    
    def create_session(self, client_id=None, ip_address=None, user_agent=None):
        """Créer une nouvelle session de conversation"""
        try:
            result = self.repository.creer_nouvelle_conversation(
                client_id=client_id,
                ip_address=ip_address,
                user_agent=user_agent
            )
            
            logger.info(f"Nouvelle session créée: {result['session_token']}" + 
                       (f" pour client {client_id}" if client_id else " (anonyme)"))
            
            return result
            
        except Exception as e:
            logger.error(f"Erreur création session : {str(e)}", exc_info=True)
            raise
    
    def process_message(self, session_token, message_text, client_id=None):
        """
        Traiter un message utilisateur
        
        Args:
            session_token: Token de la session
            message_text: Texte du message
            client_id: ID du client (optionnel, peut être récupéré de la session)
        """
        try:
            logger.info(f"Traitement message : '{message_text[:50]}...'")
            
            # Si pas de client_id fourni, essayer de le récupérer de la session
            if not client_id:
                from models.database_models import Session
                session_data = Session.get_by_token(session_token)
                if session_data:
                    client_id = session_data.get('client_id')
            
            # Analyser le message avec le NLP
            analyse = self.nlp_engine.analyser(message_text)
            
            # Récupérer l'intention principale et la confiance
            intention_nom = analyse['intention_principale']
            confiance = analyse['confiance_principale']
            entites = analyse['entites']
            
            if intention_nom and confiance > 0.3:  # Seuil de confiance minimum
                logger.info(f"Intention détectée : {intention_nom} (confiance: {confiance:.2f})")
                
                # Traiter selon l'intention avec le client_id
                result = self._traiter_intention(
                    session_token,
                    message_text,
                    intention_nom,
                    entites,
                    confiance,
                    client_id
                )
                
                return result
            
            # Intention non reconnue ou confiance trop faible
            return self._reponse_incomprise(session_token, message_text, client_id)
            
        except Exception as e:
            logger.error(f"Erreur traitement message : {str(e)}", exc_info=True)
            raise
    
    def _traiter_intention(self, session_token, message_text, intention, entites, confiance, client_id):
        """Traiter une intention reconnue"""
        
        # Passer tous les paramètres au repository, y compris client_id
        result = self.repository.traiter_message_utilisateur(
            session_token=session_token,
            message_texte=message_text,
            intention=intention,
            entites=entites,
            confiance=confiance,
            client_id=client_id
        )
        
        return result
    
    def _reponse_incomprise(self, session_token, message_text, client_id=None):
        """
        🔧 FIX : Réponse sans doublon - Le message utilisateur est déjà 
        enregistré dans traiter_message_utilisateur(), on enregistre 
        seulement la réponse du bot ici
        """
        try:
            from models.database_models import Session, Message
            
            session = Session.get_by_token(session_token)
            
            if not session:
                logger.warning(f"⚠️ Session invalide dans _reponse_incomprise: {session_token[:8]}...")
                return {
                    'reponse': (
                        "Je n'ai pas bien compris votre demande. "
                        "Pourriez-vous la reformuler ? Voici quelques exemples :\n"
                        "- Consulter votre solde\n"
                        "- Voir vos transactions\n"
                        "- Effectuer un virement\n"
                        "- Bloquer une carte\n"
                        "- Signaler une fraude"
                    ),
                    'intention': None,
                    'confiance': 0.0,
                    'session_token': session_token
                }
            
            session_id = session['session_id']
            
            # ⚠️ NE PAS enregistrer le message utilisateur ici
            # Il est déjà enregistré dans traiter_message_utilisateur()
            
            reponse = (
                "Je ne suis pas sûr de comprendre votre demande. "
                "Pourriez-vous la reformuler ? Voici quelques exemples :\n"
                "- Consulter votre solde\n"
                "- Voir vos transactions\n"
                "- Effectuer un virement\n"
                "- Bloquer une carte\n"
                "- Signaler une fraude"
            )
            
            # ✅ Enregistrer SEULEMENT la réponse du bot
            Message.create(session_id, 'bot', reponse, None, None, 0.0)
            
            return {
                'reponse': reponse,
                'intention': None,
                'confiance': 0.0,
                'session_token': session_token
            }
            
        except Exception as e:
            logger.error(f"❌ Erreur _reponse_incomprise: {str(e)}", exc_info=True)
            return {
                'reponse': "Désolé, une erreur est survenue. Pouvez-vous reformuler votre demande ?",
                'intention': None,
                'confiance': 0.0,
                'session_token': session_token
            }
    
    def add_feedback(self, session_id, message_id, pertinence, satisfaction, commentaire=None):
        """Ajouter un feedback utilisateur"""
        try:
            result = self.repository.ajouter_feedback(
                session_id=session_id,
                message_id=message_id,
                pertinence=pertinence,
                satisfaction=satisfaction,
                commentaire=commentaire
            )
            
            logger.info(f"Feedback ajouté pour message {message_id}")
            return result
            
        except Exception as e:
            logger.error(f"Erreur ajout feedback : {str(e)}", exc_info=True)
            raise