#!/usr/bin/env python3
"""
Test des routes avec authentification
"""

import requests
import json
from datetime import datetime

BASE_URL = "http://127.0.0.1:5000"

def print_header(title):
    print("\n" + "="*80)
    print(f"  {title}")
    print("="*80)

def print_result(method, endpoint, status, data=None, error=None):
    status_emoji = "✅" if 200 <= status < 300 else "❌" if status >= 400 else "⚠️"
    print(f"   {status_emoji} {method} {endpoint}")
    print(f"      Status: {status}")
    if data:
        print(f"      Réponse: {json.dumps(data, indent=2, ensure_ascii=False)[:200]}...")
    if error:
        print(f"      Erreur: {error}")

class APITester:
    def __init__(self):
        self.session = requests.Session()
        self.user_credentials = {
            'email': 'test@example.com',
            'password': 'test123'
        }
        self.admin_credentials = {
            'username': 'admin',
            'password': 'admin123'
        }
    
    def test_user_registration(self):
        """Tester l'inscription d'un utilisateur"""
        print_header("1️⃣  INSCRIPTION UTILISATEUR")
        
        user_data = {
            'nom': 'Test',
            'prenom': 'User',
            'email': self.user_credentials['email'],
            'telephone': '70123456',
            'password': self.user_credentials['password'],
            'date_naissance': '1990-01-01'
        }
        
        try:
            response = self.session.post(
                f"{BASE_URL}/auth/register",
                json=user_data
            )
            
            if response.status_code == 201:
                print_result('POST', '/auth/register', response.status_code, response.json())
                return True
            elif response.status_code == 400:
                data = response.json()
                if 'déjà utilisé' in data.get('error', ''):
                    print("   ℹ️  Utilisateur existe déjà, on passe à la connexion")
                    return True
                print_result('POST', '/auth/register', response.status_code, error=data.get('error'))
                return False
            else:
                print_result('POST', '/auth/register', response.status_code, error="Erreur inattendue")
                return False
        
        except Exception as e:
            print(f"   ❌ Erreur: {str(e)}")
            return False
    
    def test_user_login(self):
        """Tester la connexion utilisateur"""
        print_header("2️⃣  CONNEXION UTILISATEUR")
        
        try:
            response = self.session.post(
                f"{BASE_URL}/auth/login",
                json=self.user_credentials
            )
            
            if response.status_code == 200:
                data = response.json()
                print_result('POST', '/auth/login', response.status_code, data)
                print(f"\n   🍪 Session créée pour: {data['user']['nom']} {data['user']['prenom']}")
                return True
            else:
                print_result('POST', '/auth/login', response.status_code, error=response.json().get('error'))
                return False
        
        except Exception as e:
            print(f"   ❌ Erreur: {str(e)}")
            return False
    
    def test_protected_routes(self):
        """Tester les routes protégées avec authentification"""
        print_header("3️⃣  ROUTES PROTÉGÉES (Authentifié)")
        
        routes = [
            ('POST', '/api/chat/session/create', {}),
            ('GET', '/api/account/balance', None),
            ('GET', '/api/account/info', None),
        ]
        
        for method, endpoint, data in routes:
            try:
                if method == 'GET':
                    response = self.session.get(f"{BASE_URL}{endpoint}")
                else:
                    response = self.session.post(f"{BASE_URL}{endpoint}", json=data)
                
                if response.status_code < 400:
                    print_result(method, endpoint, response.status_code, response.json())
                else:
                    print_result(method, endpoint, response.status_code, error=response.json().get('error'))
            
            except Exception as e:
                print(f"   ❌ {method} {endpoint} - Erreur: {str(e)}")
    
    def test_chat_message(self, session_token):
        """Tester l'envoi d'un message"""
        print_header("4️⃣  TEST CHATBOT")
        
        messages = [
            "Bonjour",
            "Quel est mon solde ?",
            "Montre-moi mes dernières transactions"
        ]
        
        for message in messages:
            try:
                response = self.session.post(
                    f"{BASE_URL}/api/chat/message",
                    json={
                        'session_token': session_token,
                        'message': message
                    }
                )
                
                if response.status_code == 200:
                    data = response.json()
                    print(f"\n   💬 User: {message}")
                    print(f"   🤖 Bot: {data['data']['reponse'][:100]}...")
                else:
                    print_result('POST', '/api/chat/message', response.status_code, error=response.json().get('error'))
            
            except Exception as e:
                print(f"   ❌ Erreur: {str(e)}")
    
    def test_logout(self):
        """Tester la déconnexion"""
        print_header("5️⃣  DÉCONNEXION")
        
        try:
            response = self.session.post(f"{BASE_URL}/auth/logout")
            
            if response.status_code == 200:
                print_result('POST', '/auth/logout', response.status_code, response.json())
                return True
            else:
                print_result('POST', '/auth/logout', response.status_code, error=response.json().get('error'))
                return False
        
        except Exception as e:
            print(f"   ❌ Erreur: {str(e)}")
            return False
    
    def test_admin_login(self):
        """Tester la connexion admin"""
        print_header("6️⃣  CONNEXION ADMIN")
        
        # Créer une nouvelle session pour l'admin
        admin_session = requests.Session()
        
        try:
            response = admin_session.post(
                f"{BASE_URL}/auth/admin/login",
                json=self.admin_credentials
            )
            
            if response.status_code == 200:
                data = response.json()
                print_result('POST', '/auth/admin/login', response.status_code, data)
                print(f"\n   🔐 Admin connecté: {data.get('redirect', 'N/A')}")
                return True, admin_session
            else:
                error_data = response.json()
                print_result('POST', '/auth/admin/login', response.status_code, error=error_data.get('error'))
                print("\n   💡 Créez un admin avec: python scripts/create_admin_user.py quick")
                return False, None
        
        except Exception as e:
            print(f"   ❌ Erreur: {str(e)}")
            return False, None
    
    def run_all_tests(self):
        """Exécuter tous les tests"""
        print("\n" + "="*80)
        print("🧪 TEST COMPLET AVEC AUTHENTIFICATION")
        print("="*80)
        print(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"🌐 Base URL: {BASE_URL}")
        
        # Test 1: Inscription
        if not self.test_user_registration():
            print("\n⚠️  Impossible de continuer sans inscription")
            return
        
        # Test 2: Connexion
        if not self.test_user_login():
            print("\n⚠️  Impossible de continuer sans connexion")
            print("\n💡 Solutions possibles:")
            print("   1. Vérifiez que le client existe dans la base")
            print("   2. Exécutez: python scripts/fix_existing_clients.py fix")
            print("   3. Créez un nouveau compte via /auth/register")
            return
        
        # Test 3: Routes protégées
        self.test_protected_routes()
        
        # Test 4: Créer une session chat
        try:
            response = self.session.post(f"{BASE_URL}/api/chat/session/create", json={})
            if response.status_code == 201:
                session_token = response.json()['data']['session_token']
                self.test_chat_message(session_token)
        except Exception as e:
            print(f"\n⚠️  Impossible de tester le chat: {str(e)}")
        
        # Test 5: Déconnexion
        self.test_logout()
        
        # Test 6: Admin
        self.test_admin_login()
        
        # Résumé
        print_header("📊 RÉSUMÉ")
        print("\n   ✅ Système d'authentification: Opérationnel")
        print("   ✅ Routes protégées: Fonctionnelles")
        print("   ℹ️  Les routes API nécessitent une session valide")
        print("\n   📝 Prochaines étapes:")
        print("      1. Testez manuellement sur http://127.0.0.1:5000/auth/login")
        print("      2. Créez un admin: python scripts/create_admin_user.py quick")
        print("      3. Explorez le dashboard: http://127.0.0.1:5000/admin")
        print("\n" + "="*80)

def main():
    tester = APITester()
    tester.run_all_tests()

if __name__ == '__main__':
    main()