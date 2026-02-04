# app.py - VERSION CORRIGÉE AVEC GESTION SESSIONS SÉPARÉES

from flask import Flask, render_template, jsonify, session, request, redirect, url_for
from flask_session import Session
from datetime import timedelta
import os
from dotenv import load_dotenv

# ============================================================================
# CONSTANTES
# ============================================================================
API_PREFIX = '/api/'

# ============================================================================
# Configuration de l'application
# ============================================================================
load_dotenv()

app = Flask(__name__)

# Configuration des sessions
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'votre-cle-secrete-a-changer')
app.config['SESSION_TYPE'] = 'filesystem'
app.config['SESSION_FILE_DIR'] = './flask_session'
app.config['SESSION_PERMANENT'] = True
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=24)
app.config['SESSION_COOKIE_SECURE'] = False  # True en production avec HTTPS
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

Session(app)

# ============================================================================
# Utilitaires de vérification de session
# ============================================================================

def is_user_authenticated():
    """Vérifier si un utilisateur client est authentifié"""
    return session.get('is_authenticated') == True

def is_admin_authenticated():
    """Vérifier si un administrateur est authentifié"""
    return session.get('is_admin') == True

# ============================================================================
# Middleware d'authentification
# ============================================================================

@app.before_request
def check_authentication():
    """Vérifier l'authentification avant chaque requête"""
    # Routes publiques (pas besoin d'auth)
    public_routes = [
        '/',
        '/auth/login',
        '/auth/register', 
        '/auth/admin/login',
        '/auth/admin/logout',
        '/auth/logout',
        '/health',
        '/static'
    ]
    
    # Vérifier si c'est une route publique
    if any(request.path.startswith(route) for route in public_routes):
        return None
    
    # Routes admin - vérifier session admin
    if request.path.startswith('/admin'):
        if not is_admin_authenticated():
            if request.path.startswith('/admin/') and not request.path.endswith('.js'):
                return redirect(url_for('auth.admin_login_page'))
            return jsonify({
                'success': False,
                'error': 'Authentification admin requise'
            }), 401
        return None
    
    # Routes API protégées
    if request.path.startswith(API_PREFIX):
        # Routes accessibles aux deux types d'utilisateurs
        common_api_routes = ['/api/feedback/', '/api/analytics/']
        if any(request.path.startswith(route) for route in common_api_routes):
            if not is_user_authenticated() and not is_admin_authenticated():
                return jsonify({'success': False, 'error': 'Authentification requise'}), 401
            return None
        
        # Routes utilisateur uniquement
        if not is_user_authenticated():
            return jsonify({
                'success': False,
                'error': 'Authentification requise'
            }), 401
        return None
    
    # Routes web protégées (utilisateur)
    if not is_user_authenticated():
        return redirect(url_for('auth.login_page'))

# ============================================================================
# Routes principales
# ============================================================================

@app.route('/')
def landing():
    """Page d'accueil publique"""
    # Si utilisateur connecté, rediriger vers chat
    if is_user_authenticated():
        return redirect(url_for('chat'))
    # Si admin connecté, rediriger vers admin
    if is_admin_authenticated():
        return redirect(url_for('admin.dashboard'))
    return render_template('landing.html')

@app.route('/chat')
def chat():
    """Interface chatbot (protégée pour utilisateurs)"""
    if not is_user_authenticated():
        return redirect(url_for('auth.login_page'))
    return render_template('index.html')

@app.route('/health')
def health():
    """Endpoint de santé"""
    from config.database import db_config
    try:
        db_config.test_connection()
        return jsonify({
            'status': 'healthy',
            'database': 'connected',
            'authentication': 'enabled',
            'feedback_system': 'active',
            'session_type': app.config['SESSION_TYPE']
        }), 200
    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'error': str(e)
        }), 500

# ============================================================================
# Gestionnaires d'erreurs
# ============================================================================

@app.errorhandler(404)
def not_found(error):
    """Gérer les erreurs 404"""
    if request.path.startswith(API_PREFIX):
        return jsonify({
            'success': False,
            'error': 'Endpoint non trouvé',
            'path': request.path
        }), 404
    return redirect(url_for('landing'))

@app.errorhandler(500)
def internal_error(error):
    """Gérer les erreurs 500"""
    if request.path.startswith(API_PREFIX):
        return jsonify({
            'success': False,
            'error': 'Erreur interne du serveur'
        }), 500
    return render_template('auth/login.html'), 500

@app.errorhandler(401)
def unauthorized(error):
    """Gérer les erreurs 401"""
    if request.path.startswith(API_PREFIX):
        return jsonify({
            'success': False,
            'error': 'Authentification requise'
        }), 401
    # Rediriger selon le type d'accès
    if request.path.startswith('/admin'):
        return redirect(url_for('auth.admin_login_page'))
    return redirect(url_for('auth.login_page'))

# ============================================================================
# Enregistrement des blueprints
# ============================================================================

from routes.auth_routes import auth_bp
from routes.chat_routes import chat_bp
from routes.account_routes import account_bp
from routes.admin_routes import admin_bp
from routes.analytics_routes import analytics_bp
from routes.feedback_routes import feedback_bp

# Enregistrement
app.register_blueprint(auth_bp)
app.register_blueprint(chat_bp, url_prefix=API_PREFIX + 'chat')
app.register_blueprint(account_bp, url_prefix=API_PREFIX + 'account')
app.register_blueprint(admin_bp, url_prefix='/admin')
app.register_blueprint(analytics_bp, url_prefix=API_PREFIX + 'analytics')
app.register_blueprint(feedback_bp, url_prefix=API_PREFIX + 'feedback')

# ============================================================================
# Point d'entrée
# ============================================================================

if __name__ == '__main__':
    print("\n" + "="*80)
    print("🚀 Démarrage du chatbot bancaire")
    print("="*80)
    print(f"📊 URL: http://127.0.0.1:5000")
    
    # Tester la connexion DB
    from config.database import db_config
    try:
        db_config.test_connection()
        print("🗄️  Base de données: ✅ Connectée")
    except Exception as e:
        print(f"🗄️  Base de données: ❌ Erreur - {str(e)}")
    
    # Vérifier le moteur NLP
    try:
        from nlp.nlp_engine import NLPEngine
        nlp = NLPEngine()
        print("🤖 Moteur NLP: ✅ Chargé avec succès")
    except Exception as e:
        print(f"🤖 Moteur NLP: ⚠️  Erreur - {str(e)}")
    
    print("🔐 Authentification: ✅ Sessions séparées (User/Admin)")
    print(f"🍪 Sessions: {app.config['SESSION_TYPE'].title()} ({app.config['PERMANENT_SESSION_LIFETIME'].total_seconds()//3600:.0f}h)")
    print("📊 Feedback System: ✅ Activé")
    
    print("\n📋 Routes disponibles:\n")
    print("   🌐 PUBLIQUES:")
    print("   • GET  /                              - Page d'accueil")
    print("   • GET  /auth/login                    - Connexion utilisateur")
    print("   • GET  /auth/register                 - Inscription utilisateur")
    print("   • GET  /auth/admin/login              - Connexion admin")
    print("   • GET  /health                        - État de santé")
    
    print("\n   👤 UTILISATEUR (Connexion requise):")
    print("   • GET  /chat                          - Interface chatbot")
    print("   • POST /api/chat/message              - Envoyer un message")
    print("   • GET  /api/account/balance           - Consulter solde")
    print("   • GET  /api/account/transactions      - Historique transactions")
    
    print("\n   🔧 ADMIN (Connexion admin requise):")
    print("   • GET  /admin                         - Dashboard admin")
    print("   • GET  /admin/clients                 - Gestion clients")
    print("   • GET  /admin/stats                   - Statistiques")
    
    print("\n   📊 FEEDBACK:")
    print("   • POST /api/feedback/message          - Feedback sur message")
    print("   • POST /api/feedback/session          - Feedback session")
    print("   • GET  /api/feedback/stats            - Statistiques")
    
    print("="*80 + "\n")
    
    app.run(debug=True, host='127.0.0.1', port=5000)