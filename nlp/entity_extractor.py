# nlp/entity_extractor.py
import re
from typing import Dict, Any, List
from datetime import datetime, timedelta

class EntityExtractor:
    """Extraction d'entités nommées"""
    
    def __init__(self):
        self.patterns = {
            'montant': [
                r'(\d+(?:\s?\d{3})*(?:[.,]\d+)?)\s*(?:francs?|fcfa|f|cfa|xof)',
                r'(\d+(?:\s?\d{3})*(?:[.,]\d+)?)\s*$'
            ],
            'numero_compte': [
                r'(?:compte|iban|compte\s+numero)?\s*([A-Z]{2}\d{2}[A-Z0-9]{10,30})',
                r'(?:compte|numero)?\s*(\d{10,20})'
            ],
            'numero_carte': [
                r'(?:carte)?\s*(\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4})',
                r'(?:se\s+terminant\s+par|finissant\s+par)\s*(\d{4})'
            ],
            'date': [
                r'(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
                r'(aujourd\'?hui|hier|demain)',
                r'(la\s+semaine\s+derniere|le\s+mois\s+dernier)',
                r'(depuis\s+(\d+)\s+(jour|semaine|mois)s?)'
            ],
            'email': [
                r'([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})'
            ],
            'telephone': [
                r'(\+?[0-9]{1,3}[\s-]?[0-9]{2}[\s-]?[0-9]{2}[\s-]?[0-9]{2}[\s-]?[0-9]{2})'
            ]
        }
        
        # Mots-clés pour les montants en lettres
        self.nombres_lettres = {
            'un': 1, 'une': 1, 'deux': 2, 'trois': 3, 'quatre': 4, 'cinq': 5,
            'six': 6, 'sept': 7, 'huit': 8, 'neuf': 9, 'dix': 10,
            'vingt': 20, 'trente': 30, 'quarante': 40, 'cinquante': 50,
            'soixante': 60, 'cent': 100, 'cents': 100, 'mille': 1000,
            'million': 1000000, 'millions': 1000000
        }
    
    def extraire(self, texte: str) -> Dict[str, Any]:
        """Extraire toutes les entités d'un texte"""
        entites = {}
        
        # Extraire chaque type d'entité
        montant = self._extraire_montant(texte)
        if montant:
            entites['montant'] = montant
        
        compte = self._extraire_numero_compte(texte)
        if compte:
            entites['compte_destination'] = compte
        
        carte = self._extraire_numero_carte(texte)
        if carte:
            entites['numero_carte'] = carte
        
        date = self._extraire_date(texte)
        if date:
            entites['date'] = date
        
        email = self._extraire_email(texte)
        if email:
            entites['email'] = email
        
        telephone = self._extraire_telephone(texte)
        if telephone:
            entites['telephone'] = telephone
        
        return entites
    
    def _extraire_montant(self, texte: str) -> float:
        """Extraire un montant du texte"""
        texte_lower = texte.lower()
        
        # Chercher les montants en chiffres
        for pattern in self.patterns['montant']:
            match = re.search(pattern, texte_lower)
            if match:
                montant_str = match.group(1).replace(' ', '').replace(',', '.')
                try:
                    return float(montant_str)
                except:
                    continue
        
        # Chercher les montants en lettres
        montant_lettres = self._convertir_montant_lettres(texte_lower)
        if montant_lettres:
            return montant_lettres
        
        return None
    
    def _convertir_montant_lettres(self, texte: str) -> float:
        """Convertir un montant écrit en lettres en nombre"""
        total = 0
        actuel = 0
        
        mots = texte.split()
        for mot in mots:
            mot_clean = mot.strip('.,;:!?')
            if mot_clean in self.nombres_lettres:
                valeur = self.nombres_lettres[mot_clean]
                if valeur >= 1000:
                    if actuel == 0:
                        actuel = valeur
                    else:
                        actuel *= valeur
                    total += actuel
                    actuel = 0
                elif valeur == 100:
                    if actuel == 0:
                        actuel = 100
                    else:
                        actuel *= 100
                else:
                    actuel += valeur
        
        return total + actuel if total + actuel > 0 else None
    
    def _extraire_numero_compte(self, texte: str) -> str:
        """Extraire un numéro de compte"""
        for pattern in self.patterns['numero_compte']:
            match = re.search(pattern, texte, re.IGNORECASE)
            if match:
                return match.group(1)
        return None
    
    def _extraire_numero_carte(self, texte: str) -> str:
        """Extraire un numéro de carte"""
        for pattern in self.patterns['numero_carte']:
            match = re.search(pattern, texte, re.IGNORECASE)
            if match:
                # Normaliser le format
                numero = match.group(1).replace(' ', '').replace('-', '')
                return numero
        return None
    
    def _extraire_date(self, texte: str) -> str:
        """Extraire et normaliser une date"""
        texte_lower = texte.lower()
        
        # Dates relatives
        if 'aujourd\'hui' in texte_lower or 'ce jour' in texte_lower:
            return datetime.now().strftime('%Y-%m-%d')
        
        if 'hier' in texte_lower:
            return (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
        
        if 'demain' in texte_lower:
            return (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
        
        # Période relative (depuis X jours)
        match = re.search(r'depuis\s+(\d+)\s+(jour|semaine|mois)s?', texte_lower)
        if match:
            nombre = int(match.group(1))
            unite = match.group(2)
            
            if unite == 'jour':
                date = datetime.now() - timedelta(days=nombre)
            elif unite == 'semaine':
                date = datetime.now() - timedelta(weeks=nombre)
            elif unite == 'mois':
                date = datetime.now() - timedelta(days=nombre*30)
            
            return date.strftime('%Y-%m-%d')
        
        # Date explicite (jj/mm/aaaa)
        match = re.search(r'(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})', texte)
        if match:
            jour, mois, annee = match.groups()
            if len(annee) == 2:
                annee = '20' + annee
            try:
                date = datetime(int(annee), int(mois), int(jour))
                return date.strftime('%Y-%m-%d')
            except:
                pass
        
        return None
    
    def _extraire_email(self, texte: str) -> str:
        """Extraire une adresse email"""
        match = re.search(self.patterns['email'][0], texte)
        return match.group(1) if match else None
    
    def _extraire_telephone(self, texte: str) -> str:
        """Extraire un numéro de téléphone"""
        match = re.search(self.patterns['telephone'][0], texte)
        if match:
            # Normaliser le format
            telephone = match.group(1).replace(' ', '').replace('-', '')
            return telephone
        return None