# routes/auth_routes.py - VERSION CORRIGÉE AVEC SESSIONS SÉPARÉES
from flask import Blueprint, request, jsonify, session, render_template, redirect, url_for
from werkzeug.security import generate_password_hash, check_password_hash
from config.database import db_config
from utils.logger import logger
import secrets
import psycopg2

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

# ============================================================================
# UTILITAIRES DE GESTION DE SESSION
# ============================================================================

def clear_user_session():
    """Nettoyer uniquement les données de session utilisateur"""
    user_keys = ['user_id', 'client_id', 'email', 'nom', 'prenom', 'is_authenticated']
    for key in user_keys:
        session.pop(key, None)

def clear_admin_session():
    """Nettoyer uniquement les données de session admin"""
    admin_keys = ['admin_id', 'admin_email', 'admin_username', 'admin_role', 'is_admin']
    for key in admin_keys:
        session.pop(key, None)

def is_user_logged_in():
    """Vérifier si un utilisateur est connecté"""
    return session.get('is_authenticated') == True

def is_admin_logged_in():
    """Vérifier si un admin est connecté"""
    return session.get('is_admin') == True

# ============================================================================
# ROUTES CLIENTS
# ============================================================================

@auth_bp.route('/register', methods=['GET'])
def register_page():
    """Page d'inscription"""
    if is_user_logged_in():
        return redirect(url_for('chat'))
    return render_template('auth/register.html')

@auth_bp.route('/register', methods=['POST'])
def register():
    """Inscription d'un nouveau client"""
    conn = None
    cursor = None
    
    try:
        data = request.get_json() if request.is_json else request.form
        
        # Validation des données
        required_fields = ['nom', 'prenom', 'email', 'telephone', 'password', 'date_naissance']
        missing_fields = [f for f in required_fields if f not in data or not data[f]]
        
        if missing_fields:
            return jsonify({
                'success': False,
                'error': f'Champs manquants : {", ".join(missing_fields)}'
            }), 400
        
        email = data['email'].strip().lower()
        password = data['password']
        
        # Obtenir une connexion dédiée pour la transaction
        conn = db_config.pool.getconn()
        cursor = conn.cursor()
        
        # Vérifier si l'email existe déjà
        cursor.execute("SELECT client_id FROM clients WHERE email = %s", [email])
        existing_user = cursor.fetchone()
        
        if existing_user:
            return jsonify({
                'success': False,
                'error': 'Cet email est déjà utilisé'
            }), 400
        
        # Hasher le mot de passe
        password_hash = generate_password_hash(password)
        
        # Créer le client
        logger.info(f"Tentative création client : {email}")
        
        insert_client_query = """
            INSERT INTO clients (nom, prenom, email, telephone, password_hash, date_naissance, is_active)
            VALUES (%s, %s, %s, %s, %s, %s, TRUE)
            RETURNING client_id
        """
        
        client_params = [
            data['nom'].strip(),
            data['prenom'].strip(),
            email,
            data['telephone'].strip(),
            password_hash,
            data['date_naissance']
        ]
        
        cursor.execute(insert_client_query, client_params)
        result = cursor.fetchone()
        
        if not result:
            raise Exception("Échec de la création du client")
        
        client_id = result[0]
        logger.info(f"✅ Client créé avec ID : {client_id}")
        
        # COMMIT pour sauvegarder le client
        conn.commit()
        logger.info(f"✅ Client {client_id} committé dans la base")
        
        # Créer le compte bancaire
        numero_compte = f"BF{secrets.token_hex(8).upper()}"
        
        create_account_query = """
            INSERT INTO comptes_bancaires (client_id, numero_compte, type_compte, solde, devise, statut)
            VALUES (%s, %s, %s, 0.00, 'XOF', 'actif')
            RETURNING compte_id
        """
        
        try:
            cursor.execute(create_account_query, [client_id, numero_compte, 'epargne'])
            account_result = cursor.fetchone()
            logger.info(f"✅ Compte créé avec type 'epargne'")
        except Exception as e:
            logger.warning(f"Erreur création compte: {str(e)}")
            conn.rollback()
            raise
        
        if not account_result:
            raise Exception("Échec de la création du compte bancaire")
        
        compte_id = account_result[0]
        logger.info(f"✅ Compte bancaire créé avec ID : {compte_id}")
        
        # COMMIT final
        conn.commit()
        logger.info(f"✅ Transaction complète pour {email}")
        
        return jsonify({
            'success': True,
            'message': 'Inscription réussie ! Vous pouvez maintenant vous connecter.',
            'redirect': url_for('auth.login_page')
        }), 201
        
    except Exception as e:
        if conn:
            conn.rollback()
        logger.error(f"❌ Erreur inscription : {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': 'Une erreur est survenue lors de l\'inscription'
        }), 500
        
    finally:
        if cursor:
            cursor.close()
        if conn:
            db_config.pool.putconn(conn)

@auth_bp.route('/login', methods=['GET'])
def login_page():
    """Page de connexion"""
    if is_user_logged_in():
        return redirect(url_for('chat'))
    return render_template('auth/login.html')

@auth_bp.route('/login', methods=['POST'])
def login():
    """Connexion d'un client - VERSION CORRIGÉE"""
    try:
        data = request.get_json() if request.is_json else request.form
        
        email = data.get('email', '').strip().lower()
        password = data.get('password', '')
        
        if not email or not password:
            return jsonify({
                'success': False,
                'error': 'Email et mot de passe requis'
            }), 400
        
        query = """
            SELECT client_id, nom, prenom, email, password_hash
            FROM clients
            WHERE email = %s AND is_active = TRUE
        """
        
        result = db_config.execute_query(query, [email])
        
        if not result or len(result) == 0:
            return jsonify({
                'success': False,
                'error': 'Email ou mot de passe incorrect'
            }), 401
        
        user = result[0]
        
        # Vérifier le mot de passe
        if not user.get('password_hash'):
            return jsonify({
                'success': False,
                'error': 'Erreur de configuration du compte'
            }), 500
            
        if not check_password_hash(user['password_hash'], password):
            return jsonify({
                'success': False,
                'error': 'Email ou mot de passe incorrect'
            }), 401
        
        # 🔧 CORRECTION : Nettoyer seulement les données utilisateur
        clear_user_session()
        
        # Créer la session utilisateur
        session['user_id'] = user['client_id']
        session['client_id'] = user['client_id']
        session['email'] = user['email']
        session['nom'] = user['nom']
        session['prenom'] = user['prenom']
        session['is_authenticated'] = True
        session['user_type'] = 'client'
        session.permanent = True
        
        # Mettre à jour derniere_connexion
        try:
            update_query = """
                UPDATE clients 
                SET derniere_connexion = CURRENT_TIMESTAMP
                WHERE client_id = %s
            """
            db_config.execute_query(update_query, [user['client_id']], fetch=False)
        except Exception:
            pass
        
        logger.info(f"Connexion utilisateur réussie : {email}")
        
        return jsonify({
            'success': True,
            'message': 'Connexion réussie',
            'user': {
                'id': user['client_id'],
                'email': user['email'],
                'nom': user['nom'],
                'prenom': user['prenom'],
                'type': 'client'
            },
            'redirect': url_for('chat')
        }), 200
        
    except Exception as e:
        logger.error(f"Erreur connexion : {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': 'Une erreur est survenue'
        }), 500

@auth_bp.route('/logout', methods=['POST'])
def logout():
    """Déconnexion utilisateur - VERSION CORRIGÉE"""
    try:
        email = session.get('email', 'Utilisateur inconnu')
        
        # 🔧 CORRECTION : Nettoyer seulement la session utilisateur
        clear_user_session()
        
        logger.info(f"Déconnexion utilisateur : {email}")
        
        return jsonify({
            'success': True,
            'message': 'Déconnexion réussie'
        }), 200
        
    except Exception as e:
        logger.error(f"Erreur déconnexion : {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': 'Erreur lors de la déconnexion'
        }), 500

@auth_bp.route('/me', methods=['GET'])
def get_current_user():
    """Récupérer les informations de l'utilisateur connecté"""
    if not is_user_logged_in():
        return jsonify({
            'success': False,
            'error': 'Non authentifié'
        }), 401
    
    return jsonify({
        'success': True,
        'user': {
            'id': session.get('user_id'),
            'email': session.get('email'),
            'nom': session.get('nom'),
            'prenom': session.get('prenom'),
            'type': 'client'
        }
    }), 200

# ============================================================================
# ROUTES ADMIN
# ============================================================================

@auth_bp.route('/admin/login', methods=['GET'])
def admin_login_page():
    """Page de connexion admin"""
    if is_admin_logged_in():
        return redirect(url_for('admin.dashboard'))
    return render_template('auth/admin_login.html')

@auth_bp.route('/admin/login', methods=['POST'])
def admin_login():
    """Connexion admin - VERSION CORRIGÉE"""
    try:
        data = request.get_json() if request.is_json else request.form
        
        identifier = data.get('email', '').strip().lower() or data.get('username', '').strip()
        password = data.get('password', '')
        
        if not identifier or not password:
            return jsonify({
                'success': False,
                'error': 'Identifiant et mot de passe requis'
            }), 400
        
        query = """
            SELECT user_id, username, email, password_hash, role, is_active
            FROM admin_users
            WHERE (email = %s OR username = %s) AND is_active = TRUE
        """
        
        result = db_config.execute_query(query, [identifier, identifier])
        
        if not result or len(result) == 0:
            return jsonify({
                'success': False,
                'error': 'Identifiants incorrects'
            }), 401
        
        admin = result[0]
        
        # Vérifier le mot de passe
        if not admin.get('password_hash'):
            return jsonify({
                'success': False,
                'error': 'Erreur de configuration du compte'
            }), 500
            
        if not check_password_hash(admin['password_hash'], password):
            return jsonify({
                'success': False,
                'error': 'Identifiants incorrects'
            }), 401
        
        # 🔧 CORRECTION : Nettoyer seulement les données admin
        clear_admin_session()
        
        # Créer la session admin
        session['admin_id'] = admin['user_id']
        session['admin_email'] = admin['email']
        session['admin_username'] = admin['username']
        session['admin_role'] = admin['role']
        session['is_admin'] = True
        session['user_type'] = 'admin'
        session.permanent = True
        
        # Mettre à jour derniere_connexion
        try:
            update_query = """
                UPDATE admin_users 
                SET derniere_connexion = CURRENT_TIMESTAMP
                WHERE user_id = %s
            """
            db_config.execute_query(update_query, [admin['user_id']], fetch=False)
        except Exception:
            pass
        
        logger.info(f"Connexion admin réussie : {admin['email']}")
        
        return jsonify({
            'success': True,
            'message': 'Connexion admin réussie',
            'admin': {
                'id': admin['user_id'],
                'email': admin['email'],
                'username': admin['username'],
                'role': admin['role'],
                'type': 'admin'
            },
            'redirect': url_for('admin.dashboard')
        }), 200
        
    except Exception as e:
        logger.error(f"Erreur connexion admin : {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': 'Une erreur est survenue'
        }), 500

@auth_bp.route('/admin/logout', methods=['POST'])
def admin_logout():
    """Déconnexion admin - VERSION CORRIGÉE"""
    try:
        email = session.get('admin_email', 'Admin inconnu')
        
        # 🔧 CORRECTION : Nettoyer seulement la session admin
        clear_admin_session()
        
        logger.info(f"Déconnexion admin : {email}")
        
        return jsonify({
            'success': True,
            'message': 'Déconnexion réussie'
        }), 200
        
    except Exception as e:
        logger.error(f"Erreur déconnexion admin : {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'error': 'Erreur lors de la déconnexion'
        }), 500

@auth_bp.route('/admin/me', methods=['GET'])
def get_current_admin():
    """Récupérer les informations de l'administrateur connecté"""
    if not is_admin_logged_in():
        logger.warning("❌ Tentative d'accès /auth/admin/me sans session admin")
        return jsonify({
            'success': False,
            'error': 'Non authentifié',
            'redirect': url_for('auth.admin_login_page')
        }), 401
    
    admin_info = {
        'id': session.get('admin_id'),
        'email': session.get('admin_email'),
        'username': session.get('admin_username'),
        'role': session.get('admin_role'),
        'type': 'admin'
    }
    
    logger.info(f"✅ Infos admin récupérées : {admin_info['username']}")
    
    return jsonify({
        'success': True,
        'admin': admin_info
    }), 200