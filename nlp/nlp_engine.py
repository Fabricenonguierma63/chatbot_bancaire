# nlp/nlp_engine.py - VERSION FINALE CORRIGÉE
from nlp.preprocessor import TextPreprocessor
from nlp.entity_extractor import EntityExtractor
from nlp.intent_classifier import IntentClassifier
from typing import Dict, Any, List, Optional
from datetime import datetime

class NLPEngine:
    """Moteur NLP principal avec gestion du contexte conversationnel"""
    
    def __init__(self):
        self.preprocessor = TextPreprocessor()
        self.entity_extractor = EntityExtractor()
        self.intent_classifier = IntentClassifier(self.preprocessor)
        
        # Historique conversationnel pour chaque session
        self.conversation_contexts = {}
        
        # 🔧 FIX : Synonymes enrichis pour fraude et sécurité
        self.synonymes = {
            'argent': ['fonds', 'somme', 'montant', 'cash', 'liquidité'],
            'compte': ['compte bancaire', 'compte en banque', 'compte courant'],
            'carte': ['carte bancaire', 'carte bleue', 'carte de crédit', 'cb'],
            'virement': ['transfert', 'versement', 'envoi'],
            'solde': ['balance', 'disponible', 'reste'],
            # 🆕 Ajout pour fraude
            'fraude': ['arnaque', 'escroquerie', 'piratage', 'vol', 'frauduleuse', 'frauduleux'],
            'signaler': ['declarer', 'rapporter', 'notifier', 'alerter', 'signalement'],
            'bloquer': ['verrouiller', 'desactiver', 'suspendre', 'blocage']
        }
    
    def analyser(self, texte: str, session_token: Optional[str] = None) -> Dict[str, Any]:
        """
        Analyser un texte avec contexte conversationnel
        
        Args:
            texte: Le texte à analyser
            session_token: Token de session pour le contexte
        """
        # 1. Normaliser et enrichir le texte avec synonymes
        texte_enrichi = self._enrichir_texte(texte)
        
        # 2. Détecter l'intention avec contexte
        intentions = self.intent_classifier.predict(texte_enrichi, top_k=5)
        
        # 3. Ajuster les scores avec le contexte
        if session_token and session_token in self.conversation_contexts:
            intentions = self._ajuster_avec_contexte(intentions, session_token)
        
        # 4. Extraire les entités
        entites = self.entity_extractor.extraire(texte)
        
        # 5. Détecter le sentiment
        sentiment = self._detecter_sentiment(texte)
        
        # 6. Mettre à jour le contexte
        if session_token:
            self._maj_contexte(session_token, intentions, entites)
        
        # 7. Construire le résultat
        resultat = {
            'texte_original': texte,
            'timestamp': datetime.now().isoformat(),
            'intentions': [
                {
                    'nom': intent,
                    'confiance': float(score),
                    'categorie': self._get_categorie_intention(intent)
                }
                for intent, score in intentions
            ],
            'intention_principale': intentions[0][0] if intentions else None,
            'confiance_principale': float(intentions[0][1]) if intentions else 0.0,
            'intentions_alternatives': [
                {'nom': intent, 'confiance': float(score)}
                for intent, score in intentions[1:3] if score > 0.2
            ],
            'entites': entites,
            'sentiment': sentiment,
            'contexte': self.conversation_contexts.get(session_token, {}).get('dernier_sujet')
        }
        
        return resultat
    
    def _enrichir_texte(self, texte: str) -> str:
        """
        🔧 FIX : Enrichir le texte avec des synonymes pour améliorer la détection
        """
        texte_enrichi = texte.lower()
        
        # Remplacer les synonymes par les termes standards
        for terme_principal, synonymes in self.synonymes.items():
            for synonyme in synonymes:
                if synonyme in texte_enrichi:
                    # Ajouter le terme principal à la fin pour renforcer la détection
                    texte_enrichi += f" {terme_principal}"
        
        return texte_enrichi
    
    def _ajuster_avec_contexte(self, intentions: List[tuple], session_token: str) -> List[tuple]:
        """Ajuster les scores d'intention en fonction du contexte"""
        contexte = self.conversation_contexts.get(session_token, {})
        dernier_sujet = contexte.get('dernier_sujet')
        
        if not dernier_sujet:
            return intentions
        
        # Booster les intentions liées au sujet précédent
        intentions_ajustees = []
        for intent, score in intentions:
            boost = 1.0
            
            # Si l'intention est dans la même catégorie que le sujet précédent
            if self._intentions_liees(intent, dernier_sujet):
                boost = 1.2  # Augmenter de 20%
            
            intentions_ajustees.append((intent, min(score * boost, 1.0)))
        
        # Retrier
        intentions_ajustees.sort(key=lambda x: x[1], reverse=True)
        return intentions_ajustees
    
    def _intentions_liees(self, intent1: str, intent2: str) -> bool:
        """Vérifier si deux intentions sont liées"""
        categories = {
            'consultation': ['consulter_solde', 'historique_transactions'],
            'operations': ['virement', 'paiement'],
            'securite': ['bloquer_carte', 'signaler_fraude'],
            'support': ['aide_generale', 'contacter_conseiller']
        }
        
        for cat_intents in categories.values():
            if intent1 in cat_intents and intent2 in cat_intents:
                return True
        
        return False
    
    def _detecter_sentiment(self, texte: str) -> Dict[str, Any]:
        """
        🔧 FIX : Détecter le sentiment avec mots-clés fraude
        """
        texte_lower = texte.lower()
        
        # Mots positifs
        positifs = [
            'merci', 'super', 'parfait', 'génial', 'excellent', 'top',
            'bien', 'bon', 'ok', 'content', 'satisfait', 'ravi'
        ]
        
        # Mots négatifs
        negatifs = [
            'problème', 'erreur', 'bug', 'pas', 'jamais', 'rien',
            'mauvais', 'nul', 'frustré', 'mécontent', 'urgent', 'alerte'
        ]
        
        # 🆕 Mots d'urgence incluant fraude
        urgence = [
            'urgent', 'immédiat', 'tout de suite', 'maintenant', 'vite',
            'urgence', 'emergency', 'sos', 'aide', 'secours',
            'fraude', 'arnaque', 'vol', 'piratage', 'piraté', 'volé'
        ]
        
        score_positif = sum(1 for mot in positifs if mot in texte_lower)
        score_negatif = sum(1 for mot in negatifs if mot in texte_lower)
        score_urgence = sum(1 for mot in urgence if mot in texte_lower)
        
        # Déterminer le sentiment dominant
        if score_urgence >= 1:  # 🔧 Réduit de 2 à 1 pour fraude
            sentiment_type = 'urgent'
            confiance = min(score_urgence / 2, 1.0)
        elif score_negatif > score_positif:
            sentiment_type = 'negatif'
            confiance = min(score_negatif / 3, 1.0)
        elif score_positif > score_negatif:
            sentiment_type = 'positif'
            confiance = min(score_positif / 3, 1.0)
        else:
            sentiment_type = 'neutre'
            confiance = 0.5
        
        return {
            'type': sentiment_type,
            'confiance': confiance,
            'urgent': score_urgence > 0
        }
    
    def _maj_contexte(self, session_token: str, intentions: List[tuple], entites: Dict):
        """Mettre à jour le contexte conversationnel"""
        if session_token not in self.conversation_contexts:
            self.conversation_contexts[session_token] = {
                'historique_intentions': [],
                'entites_mentionnees': {},
                'dernier_sujet': None,
                'tours_conversation': 0
            }
        
        contexte = self.conversation_contexts[session_token]
        
        # Ajouter l'intention principale à l'historique
        if intentions:
            intent_principale = intentions[0][0]
            contexte['historique_intentions'].append(intent_principale)
            contexte['dernier_sujet'] = intent_principale
            
            # Garder seulement les 10 dernières intentions
            if len(contexte['historique_intentions']) > 10:
                contexte['historique_intentions'].pop(0)
        
        # Mémoriser les entités mentionnées
        for cle, valeur in entites.items():
            contexte['entites_mentionnees'][cle] = valeur
        
        # Incrémenter le compteur de tours
        contexte['tours_conversation'] += 1
    
    def _get_categorie_intention(self, intention: str) -> str:
        """Obtenir la catégorie d'une intention"""
        categories = {
            'salutation': 'social',
            'au_revoir': 'social',
            'consulter_solde': 'consultation',
            'historique_transactions': 'consultation',
            'virement': 'operation',
            'bloquer_carte': 'securite',
            'signaler_fraude': 'securite',
            'aide_generale': 'support',
            'contacter_conseiller': 'support'
        }
        return categories.get(intention, 'autre')
    
    def reinitialiser_contexte(self, session_token: str):
        """Réinitialiser le contexte d'une session"""
        if session_token in self.conversation_contexts:
            del self.conversation_contexts[session_token]
    
    def get_contexte(self, session_token: str) -> Dict:
        """Obtenir le contexte d'une session"""
        return self.conversation_contexts.get(session_token, {})
    
    def entrainer(self):
        """Réentraîner tous les modèles"""
        return self.intent_classifier.entrainer()