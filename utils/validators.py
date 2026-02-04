# utils/validators.py
import re
from typing import Optional

def validate_email(email: str) -> bool:
    """Valider une adresse email"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))

def validate_phone(phone: str) -> bool:
    """Valider un numéro de téléphone burkinabé"""
    # Format: +226XXXXXXXX ou 226XXXXXXXX ou 0XXXXXXXX
    pattern = r'^(\+?226|0)?[567]\d{7}$'
    return bool(re.match(pattern, phone.replace(' ', '').replace('-', '')))

def validate_amount(amount: float, min_amount: float = 0, max_amount: float = 10000000) -> tuple:
    """Valider un montant"""
    if amount < min_amount:
        return False, f"Le montant doit être supérieur à {min_amount} FCFA"
    if amount > max_amount:
        return False, f"Le montant ne peut pas dépasser {max_amount} FCFA"
    return True, "Montant valide"

def validate_iban(iban: str) -> bool:
    """Valider un IBAN"""
    # Format IBAN basique pour le Burkina Faso (BF)
    pattern = r'^BF\d{2}[A-Z0-9]{23}$'
    return bool(re.match(pattern, iban.replace(' ', '')))

def validate_session_token(token: Optional[str]) -> bool:
    """Valider un token de session"""
    if not token:
        return False
    # Token doit être un hash MD5 (32 caractères hexadécimaux)
    return bool(re.match(r'^[a-f0-9]{32}$', token))

def validate_message_length(message: str, max_length: int = 500) -> tuple:
    """Valider la longueur d'un message"""
    if not message or len(message.strip()) == 0:
        return False, "Le message ne peut pas être vide"
    if len(message) > max_length:
        return False, f"Le message ne peut pas dépasser {max_length} caractères"
    return True, "Message valide"

def sanitize_input(text: str) -> str:
    """Nettoyer les entrées utilisateur"""
    # Supprimer les caractères dangereux
    text = re.sub(r'[<>\"\'%;()&+]', '', text)
    # Limiter les espaces multiples
    text = re.sub(r'\s+', ' ', text)
    return text.strip()