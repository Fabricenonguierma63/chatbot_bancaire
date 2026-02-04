# utils/decorators.py - VERSION CORRIGÉE FINALE
from functools import wraps
from flask import request, jsonify, session, redirect, url_for
from utils.validators import validate_session_token
from utils.logger import logger
from models.database_models import Session
import time

# ============================================
# DÉCORATEURS D'AUTHENTIFICATION (CORRIGÉS)
# ============================================

def login_required(f):
    """Décorateur pour vérifier qu'un client est connecté"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Vérifier que le client est authentifié ET a un client_id
        if not session.get('is_authenticated') or not session.get('client_id'):
            logger.warning(f"❌ Accès refusé à {request.path} - Client non authentifié")
            
            # Si c'est une requête API (JSON), retourner une erreur JSON
            if request.is_json or request.path.startswith('/api/'):
                return jsonify({
                    'success': False,
                    'error': 'Authentification requise',
                    'redirect': url_for('auth.login_page')
                }), 401
            
            # Sinon, rediriger vers la page de connexion
            return redirect(url_for('auth.login_page'))
        
        return f(*args, **kwargs)
    
    return decorated_function

def admin_required(f):
    """Décorateur pour vérifier qu'un administrateur est connecté"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # ✅ CORRECTION : Vérifier is_admin ET admin_id
        if not session.get('is_admin') or not session.get('admin_id'):
            logger.warning(f"❌ Accès refusé à {request.path} - Admin non authentifié")
            
            # Si c'est une requête API/AJAX, retourner JSON
            if request.is_json or request.path.startswith('/api/') or request.path.startswith('/admin/'):
                return jsonify({
                    'success': False,
                    'error': 'Authentification administrateur requise',
                    'redirect': url_for('auth.admin_login_page')
                }), 401  # ✅ CORRECTION : 401 au lieu de 403
            
            # ✅ CORRECTION : Rediriger vers la page de connexion ADMIN
            return redirect(url_for('auth.admin_login_page'))
        
        return f(*args, **kwargs)
    
    return decorated_function

def optional_login(f):
    """Décorateur pour les routes qui fonctionnent avec ou sans authentification"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Passer l'info d'authentification au contexte
        request.is_authenticated = session.get('is_authenticated', False)
        request.current_user_id = session.get('client_id')
        request.is_admin_user = session.get('is_admin', False)
        return f(*args, **kwargs)
    return decorated_function

# ============================================
# DÉCORATEURS DE SESSION CHATBOT (EXISTANTS)
# ============================================

def require_session(f):
    """Décorateur pour vérifier la session chatbot"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        data = request.get_json() or {}
        session_token = data.get('session_token') or request.args.get('session_token')
        
        if not validate_session_token(session_token):
            return jsonify({
                'success': False,
                'error': 'Token de session invalide'
            }), 401
        
        # Vérifier que la session existe et est active
        session_obj = Session.get_by_token(session_token)
        if not session_obj:
            return jsonify({
                'success': False,
                'error': 'Session expirée ou invalide'
            }), 401
        
        # Ajouter la session au contexte de la requête
        request.session_data = session_obj
        
        return f(*args, **kwargs)
    
    return decorated_function

# ============================================
# DÉCORATEURS UTILITAIRES
# ============================================

def log_request(f):
    """Décorateur pour logger les requêtes"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        start_time = time.time()
        
        # Logger la requête entrante
        user_info = ""
        if session.get('client_id'):
            user_info = f" [Client: {session.get('client_id')} - {session.get('email', 'N/A')}]"
        elif session.get('admin_id'):
            user_info = f" [Admin: {session.get('admin_username', 'N/A')}]"
        
        logger.info(f"📨 {request.method} {request.path} depuis {request.remote_addr}{user_info}")
        
        # Exécuter la fonction
        response = f(*args, **kwargs)
        
        # Calculer le temps d'exécution
        duration = time.time() - start_time
        logger.info(f"✅ Requête traitée en {duration:.3f}s")
        
        return response
    
    return decorated_function

def handle_errors(f):
    """Décorateur pour gérer les erreurs"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        try:
            return f(*args, **kwargs)
        except ValueError as e:
            logger.warning(f"⚠️  Erreur de validation : {str(e)}")
            return jsonify({
                'success': False,
                'error': str(e)
            }), 400
        except PermissionError as e:
            logger.warning(f"🚫 Erreur de permission : {str(e)}")
            return jsonify({
                'success': False,
                'error': 'Permission refusée'
            }), 403
        except Exception as e:
            logger.error(f"❌ Erreur inattendue : {str(e)}", exc_info=True)
            return jsonify({
                'success': False,
                'error': 'Erreur interne du serveur'
            }), 500
    
    return decorated_function

def rate_limit(max_requests: int = 100, window: int = 60):
    """Décorateur pour limiter le taux de requêtes"""
    request_counts = {}
    
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            client_ip = request.remote_addr
            current_time = time.time()
            
            # Nettoyer les anciennes entrées
            request_counts[client_ip] = [
                timestamp for timestamp in request_counts.get(client_ip, [])
                if current_time - timestamp < window
            ]
            
            # Vérifier la limite
            if len(request_counts.get(client_ip, [])) >= max_requests:
                logger.warning(f"⚠️  Rate limit dépassé pour {client_ip}")
                return jsonify({
                    'success': False,
                    'error': 'Trop de requêtes. Veuillez réessayer plus tard.'
                }), 429
            
            # Ajouter la requête actuelle
            request_counts.setdefault(client_ip, []).append(current_time)
            
            return f(*args, **kwargs)
        
        return decorated_function
    
    return decorator