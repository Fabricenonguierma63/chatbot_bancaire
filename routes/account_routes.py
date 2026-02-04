# routes/account_routes.py
from flask import Blueprint, request, jsonify, session
from services.chat_service import ChatService
from utils.decorators import login_required, log_request

account_bp = Blueprint('account', __name__)
chat_service = ChatService()

@account_bp.route('/balance', methods=['GET'])
@login_required
@log_request
def get_balance():
    """Obtenir le solde (protégé)"""
    try:
        # Utiliser le client_id de la session au lieu du paramètre
        client_id = session.get('client_id')
        
        if not client_id:
            return jsonify({
                'success': False, 
                'error': 'Session invalide'
            }), 401
        
        result = chat_service.get_account_balance(client_id)
        
        return jsonify({
            'success': True, 
            'data': result,
            'client': {
                'id': client_id,
                'nom': session.get('nom'),
                'prenom': session.get('prenom')
            }
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@account_bp.route('/transactions', methods=['GET'])
@login_required
@log_request
def get_transactions():
    """Obtenir l'historique (protégé)"""
    try:
        client_id = session.get('client_id')
        compte_id = request.args.get('compte_id', type=int)
        limit = request.args.get('limit', 10, type=int)
        
        if not compte_id:
            return jsonify({
                'success': False, 
                'error': 'compte_id requis'
            }), 400
        
        # Vérifier que le compte appartient bien au client connecté
        from config.database import db_config
        check_query = """
        SELECT compte_id FROM comptes_bancaires 
        WHERE compte_id = %s AND client_id = %s
        """
        compte = db_config.execute_query(check_query, [compte_id, client_id])
        
        if not compte:
            return jsonify({
                'success': False, 
                'error': 'Compte non trouvé ou non autorisé'
            }), 403
        
        result = chat_service.get_transaction_history(compte_id, limit)
        
        return jsonify({
            'success': True, 
            'data': result,
            'client_id': client_id
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@account_bp.route('/info', methods=['GET'])
@login_required
def get_account_info():
    """Obtenir les informations du compte client (protégé)"""
    try:
        client_id = session.get('client_id')
        
        from config.database import db_config
        
        # Récupérer les infos client
        client_query = """
        SELECT 
            client_id,
            nom,
            prenom,
            email,
            telephone,
            date_naissance,
            date_creation
        FROM clients
        WHERE client_id = %s
        """
        
        client = db_config.execute_query(client_query, [client_id])
        
        if not client:
            return jsonify({
                'success': False, 
                'error': 'Client non trouvé'
            }), 404
        
        # Récupérer les comptes bancaires
        comptes_query = """
        SELECT 
            compte_id,
            numero_compte,
            type_compte,
            solde,
            devise,
            statut,
            date_creation
        FROM comptes_bancaires
        WHERE client_id = %s AND statut = 'actif'
        """
        
        comptes = db_config.execute_query(comptes_query, [client_id])
        
        return jsonify({
            'success': True,
            'data': {
                'client': client[0],
                'comptes': comptes
            }
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@account_bp.route('/update', methods=['PUT'])
@login_required
def update_account():
    """Mettre à jour les informations du compte (protégé)"""
    try:
        client_id = session.get('client_id')
        data = request.get_json()
        
        from config.database import db_config
        
        # Champs autorisés à la modification
        allowed_fields = ['telephone', 'email']
        update_fields = []
        values = []
        
        for field in allowed_fields:
            if field in data:
                update_fields.append(f"{field} = %s")
                values.append(data[field])
        
        if not update_fields:
            return jsonify({
                'success': False,
                'error': 'Aucun champ à mettre à jour'
            }), 400
        
        values.append(client_id)
        
        query = f"""
        UPDATE clients 
        SET {', '.join(update_fields)}
        WHERE client_id = %s
        RETURNING client_id, nom, prenom, email, telephone
        """
        
        result = db_config.execute_query(query, values)
        
        if result:
            # Mettre à jour la session
            if 'email' in data:
                session['email'] = data['email']
            
            return jsonify({
                'success': True,
                'message': 'Informations mises à jour',
                'data': result[0]
            }), 200
        
        return jsonify({
            'success': False,
            'error': 'Échec de la mise à jour'
        }), 500
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500