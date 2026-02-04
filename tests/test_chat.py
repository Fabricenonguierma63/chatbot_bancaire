"""Script pour tester l'endpoint de chat"""
import requests
import json

def test_chat_endpoint():
    """Tester l'API de chat"""
    
    print("\n" + "="*80)
    print("🧪 TEST DE L'ENDPOINT DE CHAT")
    print("="*80 + "\n")
    
    url = "http://127.0.0.1:5000/api/chat/message"
    
    # Messages de test
    test_messages = [
        {
            "message": "Bonjour",
            "description": "Salutation simple"
        },
        {
            "message": "Quel est mon solde ?",
            "description": "Demande de solde"
        },
        {
            "message": "Je veux faire un virement",
            "description": "Demande de virement"
        }
    ]
    
    print("🌐 URL de test:", url)
    print()
    
    for i, test in enumerate(test_messages, 1):
        print(f"{i}. Test: {test['description']}")
        print(f"   Message: '{test['message']}'")
        
        # Essayer différents formats de requête
        payloads = [
            {"message": test['message']},
            {"text": test['message']},
            {"content": test['message']},
            {"msg": test['message']},
        ]
        
        for payload in payloads:
            try:
                response = requests.post(
                    url,
                    json=payload,
                    headers={"Content-Type": "application/json"},
                    timeout=5
                )
                
                if response.status_code == 200:
                    print(f"   ✅ Format accepté: {list(payload.keys())[0]}")
                    print(f"   Réponse: {json.dumps(response.json(), indent=6, ensure_ascii=False)}")
                    break
                elif response.status_code == 400:
                    try:
                        error = response.json()
                        print(f"   ❌ {list(payload.keys())[0]}: {error.get('error', 'Erreur inconnue')}")
                    except:
                        print(f"   ❌ {list(payload.keys())[0]}: {response.text}")
                else:
                    print(f"   ⚠️  Status {response.status_code}: {response.text}")
            
            except requests.exceptions.ConnectionError:
                print("   ❌ Impossible de se connecter au serveur")
                print("   💡 Assurez-vous que 'python app.py' est en cours d'exécution")
                return
            except Exception as e:
                print(f"   ❌ Erreur: {str(e)}")
        
        print()
    
    print("="*80)
    print("💡 RECOMMANDATIONS")
    print("="*80)
    print()
    print("Si tous les tests échouent, vérifiez:")
    print("1. Le fichier 'routes/chat_routes.py' pour voir le format attendu")
    print("2. Les logs de Flask dans le terminal où tourne app.py")
    print("3. Que le client_id est optionnel ou fourni")
    print()
    print("="*80 + "\n")


def show_route_info():
    """Afficher les informations sur les routes disponibles"""
    
    print("\n" + "="*80)
    print("📋 ROUTES DISPONIBLES")
    print("="*80 + "\n")
    
    try:
        response = requests.get("http://127.0.0.1:5000/", timeout=5)
        print(f"✅ Application accessible sur http://127.0.0.1:5000/")
    except:
        print("❌ Application non accessible")
        return
    
    print("\nRoutes probables:")
    print("  • GET  /                    - Page d'accueil")
    print("  • POST /api/chat/message    - Envoyer un message")
    print("  • GET  /api/chat/history    - Historique des messages")
    print("  • POST /api/chat/session    - Créer une session")
    
    print("\n" + "="*80 + "\n")


if __name__ == '__main__':
    try:
        show_route_info()
        test_chat_endpoint()
    except KeyboardInterrupt:
        print("\n\n👋 Test interrompu\n")
    except Exception as e:
        print(f"\n❌ Erreur: {str(e)}\n")
        import traceback
        traceback.print_exc()