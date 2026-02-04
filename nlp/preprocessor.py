# nlp/preprocessor.py - VERSION AMÉLIORÉE
import re
import unicodedata
from typing import List, Dict
from config.database import db_config

class TextPreprocessor:
    """Prétraitement avancé du texte pour le NLP"""
    
    def __init__(self):
        self.stopwords = self._load_stopwords()
        
        # Corrections orthographiques courantes
        self.corrections = {
            # Fautes de frappe courantes
            'slde': 'solde',
            'slode': 'solde',
            'sode': 'solde',
            'virmnt': 'virement',
            'viremnt': 'virement',
            'transfrt': 'transfert',
            'transfere': 'transfert',
            'karte': 'carte',
            'cart': 'carte',
            'bloké': 'bloquer',
            'bloqué': 'bloquer',
            'transaktion': 'transaction',
            'transaxion': 'transaction',
            
            # Abréviations
            'cb': 'carte bancaire',
            'cpt': 'compte',
            'cmpt': 'compte',
            'trsf': 'transfert',
            'virt': 'virement',
            'transa': 'transaction',
            'histo': 'historique',
            
            # Langage familier
            'fric': 'argent',
            'thune': 'argent',
            'oseille': 'argent',
            'blé': 'argent',
            'sous': 'argent',
            'roro': 'argent',
            'pognon': 'argent',
            
            # Variantes
            'cest': "c'est",
            'jai': "j'ai",
            'jveux': 'je veux',
            'jsais': 'je sais',
            'jvoudrais': 'je voudrais',
            'ya': 'il y a',
            'pk': 'pourquoi',
            'koi': 'quoi',
            'ki': 'qui',
            'ke': 'que',
            'kil': "qu'il"
        }
        
        # Expansions d'abréviations bancaires
        self.expansions_bancaires = {
            'iban': 'numero compte international',
            'rib': 'releve identite bancaire',
            'bic': 'code identification banque',
            'sepa': 'virement europeen',
            'fcfa': 'francs',
            'xof': 'francs',
            'atm': 'distributeur automatique',
            'dab': 'distributeur automatique'
        }
    
    def _load_stopwords(self) -> set:
        """Charger les stopwords depuis la base de données"""
        try:
            query = "SELECT mot FROM stopwords WHERE langue = 'fr'"
            result = db_config.execute_query(query)
            return set(row['mot'] for row in result)
        except:
            # Stopwords de base si la DB n'est pas accessible
            return {
                'le', 'la', 'les', 'un', 'une', 'des', 'de', 'du', 'à', 'au',
                'et', 'ou', 'mais', 'donc', 'or', 'ni', 'car', 'je', 'tu',
                'il', 'elle', 'nous', 'vous', 'ils', 'elles'
            }
    
    def normaliser(self, texte: str) -> str:
        """Normaliser le texte avec corrections orthographiques"""
        # Minuscules
        texte = texte.lower()
        
        # Supprimer les accents
        texte = ''.join(
            c for c in unicodedata.normalize('NFD', texte)
            if unicodedata.category(c) != 'Mn'
        )
        
        # Corriger les fautes courantes
        mots = texte.split()
        mots_corriges = []
        for mot in mots:
            mot_clean = re.sub(r'[^\w]', '', mot)
            if mot_clean in self.corrections:
                mots_corriges.append(self.corrections[mot_clean])
            elif mot_clean in self.expansions_bancaires:
                mots_corriges.append(self.expansions_bancaires[mot_clean])
            else:
                mots_corriges.append(mot)
        
        return ' '.join(mots_corriges)
    
    def tokeniser(self, texte: str) -> List[str]:
        """Tokeniser le texte en mots"""
        # Gérer les apostrophes françaises
        texte = re.sub(r"l'", "le ", texte)
        texte = re.sub(r"d'", "de ", texte)
        texte = re.sub(r"j'", "je ", texte)
        texte = re.sub(r"c'", "ce ", texte)
        texte = re.sub(r"m'", "me ", texte)
        texte = re.sub(r"t'", "te ", texte)
        texte = re.sub(r"s'", "se ", texte)
        texte = re.sub(r"n'", "ne ", texte)
        
        # Supprimer la ponctuation
        texte = re.sub(r"[^\w\s]", ' ', texte)
        
        # Diviser en tokens et supprimer les espaces multiples
        tokens = [t for t in texte.split() if t]
        
        return tokens
    
    def supprimer_stopwords(self, tokens: List[str]) -> List[str]:
        """Supprimer les stopwords intelligemment"""
        # Ne pas supprimer les stopwords des expressions importantes
        expressions_protegees = {
            'je veux', 'je voudrais', 'jai besoin', 'il y a',
            'cest quoi', 'ou est', 'comment faire'
        }
        
        texte_complet = ' '.join(tokens)
        
        # Vérifier si on a une expression protégée
        for expr in expressions_protegees:
            if expr in texte_complet:
                return tokens  # Garder tous les mots
        
        # Sinon, supprimer normalement
        return [token for token in tokens if token not in self.stopwords]
    
    def lemmatiser(self, tokens: List[str]) -> List[str]:
        """Lemmatisation avancée pour le français"""
        lemmes = []
        
        for token in tokens:
            lemme = token
            
            # Règles de lemmatisation améliorées
            
            # 1. Pluriels
            if token.endswith('aux'):
                lemme = token[:-3] + 'al'
            elif token.endswith('eux'):
                if len(token) > 4:
                    lemme = token[:-3] + 'eux'  # Certains restent identiques
            elif token.endswith('s') and len(token) > 3:
                # Éviter de supprimer le s de "toujours", "alors", etc.
                if not token.endswith(('us', 'is', 'os', 'as', 'es')):
                    lemme = token[:-1]
            
            # 2. Verbes en -er (1er groupe)
            if token.endswith(('ais', 'ait', 'aient', 'ions', 'iez')):
                lemme = token[:token.rfind('ai')] + 'er'
            elif token.endswith(('ai', 'as', 'a', 'âmes', 'âtes', 'èrent')):
                if len(token) > 3 and not token in ['la', 'ma', 'sa', 'ta']:
                    lemme = token.rstrip('aâè') + 'er'
            elif token.endswith(('é', 'ée', 'és', 'ées')):
                if len(token) > 3:
                    lemme = token.rstrip('és') + 'er'
            elif token.endswith(('ant', 'ants')):
                if len(token) > 4:
                    lemme = token.rstrip('ants') + 'er'
            
            # 3. Verbes en -ir (2ème groupe)
            if token.endswith(('issais', 'issait', 'issaient', 'issions', 'issiez')):
                lemme = token[:token.rfind('iss')] + 'ir'
            elif token.endswith(('is', 'it', 'îmes', 'îtes', 'irent')):
                if len(token) > 3:
                    lemme = token.rstrip('itîî') + 'ir'
            
            # 4. Formes féminines
            if token.endswith('euse') and len(token) > 5:
                lemme = token[:-4] + 'eur'
            elif token.endswith('trice') and len(token) > 6:
                lemme = token[:-5] + 'teur'
            elif token.endswith('ive') and len(token) > 4:
                lemme = token[:-3] + 'if'
            
            lemmes.append(lemme)
        
        return lemmes
    
    def extraire_ngrams(self, tokens: List[str], n: int = 2) -> List[str]:
        """Extraire les n-grammes pour capturer les expressions"""
        ngrams = []
        for i in range(len(tokens) - n + 1):
            ngram = ' '.join(tokens[i:i+n])
            ngrams.append(ngram)
        return ngrams
    
    def pretraiter(self, texte: str, supprimer_stopwords: bool = True, 
                   avec_ngrams: bool = True) -> List[str]:
        """Pipeline complet de prétraitement amélioré"""
        # 1. Normalisation avec corrections
        texte_normalise = self.normaliser(texte)
        
        # 2. Tokenisation
        tokens = self.tokeniser(texte_normalise)
        
        # 3. Extraire les bigrammes avant de supprimer les stopwords
        bigrammes = []
        if avec_ngrams and len(tokens) > 1:
            bigrammes = self.extraire_ngrams(tokens, 2)
        
        # 4. Supprimer stopwords
        if supprimer_stopwords:
            tokens = self.supprimer_stopwords(tokens)
        
        # 5. Lemmatisation
        tokens = self.lemmatiser(tokens)
        
        # 6. Combiner tokens et bigrammes importants
        tokens_finaux = tokens + [bg for bg in bigrammes if self._est_bigramme_important(bg)]
        
        return tokens_finaux
    
    def _est_bigramme_important(self, bigramme: str) -> bool:
        """Déterminer si un bigramme est important pour l'analyse"""
        bigrammes_importants = {
            'carte bancaire', 'compte bancaire', 'solde compte',
            'historique transactions', 'derniere transaction',
            'faire virement', 'bloquer carte', 'signaler fraude',
            'parler conseiller', 'service client', 'mon compte',
            'mon solde', 'ma carte', 'mes transactions'
        }
        
        return bigramme in bigrammes_importants
    
    def analyser_structure(self, texte: str) -> Dict[str, any]:
        """Analyser la structure du texte pour détecter les questions, etc."""
        structure = {
            'est_question': False,
            'est_negation': False,
            'est_imperatif': False,
            'mots_interrogatifs': [],
            'verbes_action': []
        }
        
        texte_lower = texte.lower()
        
        # Détection de questions
        if '?' in texte or texte_lower.startswith(('comment', 'quoi', 'qui', 'que', 'quel', 
                                                     'où', 'pourquoi', 'quand', 'combien')):
            structure['est_question'] = True
            
            mots_question = ['comment', 'quoi', 'qui', 'que', 'quel', 'où', 'pourquoi', 
                            'quand', 'combien', 'est-ce', 'puis-je', 'peux-tu']
            structure['mots_interrogatifs'] = [m for m in mots_question if m in texte_lower]
        
        # Détection de négation
        if any(neg in texte_lower for neg in ['ne pas', 'pas', 'jamais', 'rien', 'aucun']):
            structure['est_negation'] = True
        
        # Détection d'impératif/demande
        verbes_action = ['montre', 'affiche', 'donne', 'envoie', 'fais', 'bloque', 
                         'vérifie', 'consulte', 'voir', 'faire', 'bloquer']
        structure['verbes_action'] = [v for v in verbes_action if v in texte_lower]
        if structure['verbes_action']:
            structure['est_imperatif'] = True
        
        return structure