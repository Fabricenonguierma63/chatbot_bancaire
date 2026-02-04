"""Script pour tester toutes les routes de l'API"""
import requests
import json
from datetime import datetime

BASE_URL = "http://127.0.0.1:5000"

def print_section(title):
    print("\n" + "="*80)
    print(f"🧪 {title}")
    print("="*80 + "\n")

def test_route(method, endpoint, data=None, params=None, session_token=None):
    """Tester une route et afficher le résultat"""
    url = f"{BASE_URL}{endpoint}"
    
    headers = {'Content-Type': 'application/json'}
    
    try:
        if method == 'GET':
            response = requests.get(url, params=params, headers=headers, timeout=5)
        elif method == 'POST':
            response = requests.post(url, json=data, headers=headers, timeout=5)
        else:
            print(f"   ⚠️  Méthode {method} non supportée")
            return None
        
        status_icon = "✅" if response.status_code < 400 else "❌"
        print(f"   {status_icon} {method} {endpoint}")
        print(f"      Status: {response.status_code}")
        
        try:
            response_data = response.json()
            if response.status_code < 400:
                print(f"      Réponse: {json.dumps(response_data, indent=6, ensure_ascii=False)[:200]}...")
            else:
                print(f"      Erreur: {response_data.get('error', 'Erreur inconnue')}")
            return response_data
        except:
            print(f"      Réponse (texte): {response.text[:100]}")
            return None
    
    except requests.exceptions.ConnectionError:
        print(f"   ❌ {method} {endpoint}")
        print(f"      Erreur: Impossible de se connecter")
        print(f"      💡 Assurez-vous que l'application Flask est lancée")
        return None
    except Exception as e:
        print(f"   ❌ {method} {endpoint}")
        print(f"      Erreur: {str(e)}")
        return None

def run_all_tests():
    """Exécuter tous les tests"""
    
    print("\n" + "="*80)
    print("🚀 TEST COMPLET DES ROUTES DE L'API")
    print("="*80)
    
    # 1. Test de la page d'accueil
    print_section("1. Pages HTML")
    test_route('GET', '/')
    test_route('GET', '/admin')
    test_route('GET', '/health')
    
    # 2. Test de création de session
    print_section("2. Création de session")
    session_data = test_route('POST', '/api/chat/session/create', data={})
    
    session_token = None
    if session_data and session_data.get('success'):
        session_token = session_data['data'].get('session_token')
        print(f"\n   📝 Session token: {session_token[:30]}..." if session_token else "   ❌ Pas de token")
    
    # 3. Test d'envoi de message
    if session_token:
        print_section("3. Envoi de messages")
        
        messages_test = [
            "Bonjour",
            "Quel est mon solde ?",
            "Mes dernières transactions",
            "Je veux bloquer ma carte"
        ]
        
        for message in messages_test:
            print(f"\n   💬 Message: '{message}'")
            response = test_route('POST', '/api/chat/message', data={
                'session_token': session_token,
                'message': message
            })
            
            if response and response.get('success'):
                data = response['data']
                print(f"      🤖 Réponse: {data.get('reponse', '')[:80]}...")
                print(f"      🎯 Intention: {data.get('intention')} ({data.get('confiance', 0)*100:.1f}%)")
    else:
        print("\n   ⚠️  Tests de messages ignorés (pas de session)")
    
    # 4. Test des routes admin
    print_section("4. Routes Admin")
    test_route('GET', '/api/admin/stats')
    test_route('POST', '/api/admin/train')
    
    # 5. Test des routes account
    print_section("5. Routes Account")
    test_route('GET', '/api/account/balance', params={'client_id': 1})
    test_route('GET', '/api/account/transactions', params={'compte_id': 1, 'limit': 5})
    
    # 6. Test des routes analytics
    print_section("6. Routes Analytics")
    test_route('GET', '/api/analytics/performance')
    test_route('GET', '/api/analytics/intents')
    test_route('GET', '/api/analytics/fraud')
    
    # 7. Test NLP
    print_section("7. Analyse NLP")
    test_route('POST', '/api/nlp/analyze', data={
        'texte': 'Je voudrais consulter mon solde'
    })
    
    # 8. Test feedback
    if session_token:
        print_section("8. Feedback")
        test_route('POST', '/api/chat/feedback', data={
            'session_id': 1,
            'message_id': 1,
            'pertinence': True,
            'satisfaction': 5,
            'commentaire': 'Excellent service'
        })
    
    # Résumé
    print("\n" + "="*80)
    print("✅ TESTS TERMINÉS")
    print("="*80)
    print("\n💡 Consultez les résultats ci-dessus pour identifier les routes qui fonctionnent")
    print("💡 Les routes avec ✅ sont opérationnelles")
    print("💡 Les routes avec ❌ nécessitent une correction\n")


if __name__ == '__main__':
    try:
        run_all_tests()
    except KeyboardInterrupt:
        print("\n\n👋 Tests interrompus\n")
    except Exception as e:
        print(f"\n❌ Erreur fatale: {str(e)}\n")
        import traceback
        traceback.print_exc()