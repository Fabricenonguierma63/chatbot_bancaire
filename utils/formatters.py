# utils/formatters.py
from datetime import datetime
from typing import Any, Dict, List, Optional

def format_currency(amount: float, devise: str = 'FCFA') -> str:
    """Formater un montant en devise"""
    return f"{amount:,.0f} {devise}".replace(',', ' ')

def format_date(date: datetime, format_type: str = 'short') -> str:
    """Formater une date"""
    if format_type == 'short':
        return date.strftime('%d/%m/%Y')
    elif format_type == 'long':
        return date.strftime('%d %B %Y à %H:%M')
    elif format_type == 'time':
        return date.strftime('%H:%M')
    elif format_type == 'datetime':
        return date.strftime('%d/%m/%Y %H:%M')
    return date.isoformat()

def format_account_number(account_number: str) -> str:
    """Formater un numéro de compte (masquer partiellement)"""
    if len(account_number) <= 8:
        return account_number
    # Afficher seulement les 4 premiers et 4 derniers chiffres
    return f"{account_number[:4]}...{account_number[-4:]}"

def format_card_number(card_number: str) -> str:
    """Formater un numéro de carte (masquer)"""
    if len(card_number) < 4:
        return '*' * len(card_number)
    # Afficher seulement les 4 derniers chiffres
    return f"****-****-****-{card_number[-4:]}"

def format_response(data: Any, success: bool = True, message: Optional[str] = None) -> Dict:
    """Formater une réponse API standard"""
    response = {
        'success': success,
        'timestamp': datetime.now().isoformat()
    }
    
    if data is not None:
        response['data'] = data
    
    if message:
        response['message'] = message
    
    return response

def format_error_response(error: str, code: Optional[str] = None) -> Dict:
    """Formater une réponse d'erreur"""
    response = {
        'success': False,
        'error': error,
        'timestamp': datetime.now().isoformat()
    }
    
    if code:
        response['error_code'] = code
    
    return response

def format_transaction_list(transactions: List[Dict]) -> str:
    """Formater une liste de transactions pour affichage"""
    if not transactions:
        return "Aucune transaction trouvée."
    
    result = "Vos dernières transactions :\n\n"
    
    for trans in transactions[:5]:  # Limiter à 5
        date = format_date(trans['date_transaction'], 'datetime')
        montant = format_currency(trans['montant'])
        type_trans = trans['type_transaction'].upper()
        description = trans.get('description', 'N/A')
        
        result += f"• {date} - {type_trans}\n"
        result += f"  Montant: {montant}\n"
        if description != 'N/A':
            result += f"  {description}\n"
        result += "\n"
    
    return result.strip()

def format_percentage(value: float, decimals: int = 1) -> str:
    """Formater un pourcentage"""
    return f"{value:.{decimals}f}%"