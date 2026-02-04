"""Script pour tester la création de session"""
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from repositories.chatbot_repository import ChatbotRepository
from models.database_models import Session
from config.database import db_config

def test_session_creation():
    """Tester la création de session"""
    
    print("\n" + "="*80)
    print("🧪 TEST DE CRÉATION DE SESSION")
    print("="*80 + "\n")
    
    # Test 1 : Via le modèle Session directement
    print("1️⃣  Test de Session.create()...")
    try:
        session_token = Session.create(
            client_id=None,
            ip_address="127.0.0.1",
            user_agent="Test Script"
        )
        
        print(f"   ✅ Session.create() retourne: {session_token}")
        print(f"   📋 Type: {type(session_token)}")
        
        if session_token:
            print(f"   ✅ Token généré: {session_token[:30]}...")
        else:
            print(f"   ❌ Token est None ou vide!")
        
    except Exception as e:
        print(f"   ❌ Erreur Session.create(): {str(e)}")
        import traceback
        traceback.print_exc()
    
    print()
    
    # Test 2 : Via le repository
    print("2️⃣  Test via ChatbotRepository...")
    
    chatbot_repo = ChatbotRepository()
    
    try:
        result = chatbot_repo.creer_nouvelle_conversation(
            client_id=None,
            ip_address="127.0.0.1",
            user_agent="Test Script"
        )
        
        print("   ✅ creer_nouvelle_conversation() réussie!")
        print(f"\n   📋 Résultat complet:")
        for key, value in result.items():
            print(f"      • {key}: {value}")
        
        # Vérifier que session_token existe
        if 'session_token' in result and result['session_token']:
            print(f"\n   ✅ session_token présent et valide!")
        else:
            print(f"\n   ❌ session_token MANQUANT ou vide!")
        
    except Exception as e:
        print(f"   ❌ Erreur: {str(e)}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "="*80)
    
    # Test 3 : Vérifier la fonction SQL
    print("\n3️⃣  Vérification de la fonction SQL creer_session()...")
    
    try:
        check_query = """
        SELECT EXISTS (
            SELECT FROM pg_proc 
            WHERE proname = 'creer_session'
        )
        """
        exists = db_config.execute_query(check_query)[0]['exists']
        
        if exists:
            print("   ✅ La fonction creer_session() existe")
            
            # Tester directement la fonction
            print("\n4️⃣  Test direct de la fonction SQL...")
            result = db_config.call_function('creer_session', [None, '127.0.0.1', 'Test Direct'])
            
            if result:
                print("   ✅ Fonction SQL retourne des données")
                print(f"   📋 Colonnes: {list(result[0].keys())}")
                print(f"\n   📋 Données retournées:")
                for key, value in result[0].items():
                    print(f"      • {key}: {value}")
            else:
                print("   ❌ Fonction SQL ne retourne rien")
        else:
            print("   ❌ La fonction creer_session() n'existe pas!")
            print("\n   💡 Vous devez créer cette fonction dans PostgreSQL")
    
    except Exception as e:
        print(f"   ❌ Erreur: {str(e)}")
        import traceback
        traceback.print_exc()
    
    # Test 4 : Vérifier la structure de la table
    print("\n" + "="*80)
    print("\n5️⃣  Structure de la table sessions_conversation...")
    
    try:
        structure_query = """
        SELECT column_name, data_type, is_nullable
        FROM information_schema.columns
        WHERE table_name = 'sessions_conversation'
        ORDER BY ordinal_position
        """
        columns = db_config.execute_query(structure_query)
        
        for col in columns:
            nullable = "NULL" if col['is_nullable'] == 'YES' else "NOT NULL"
            print(f"   • {col['column_name']:<25} {col['data_type']:<20} {nullable}")
        
        # Vérifier si session_token existe
        has_token = any(col['column_name'] == 'session_token' for col in columns)
        
        if has_token:
            print("\n   ✅ La colonne 'session_token' existe")
        else:
            print("\n   ❌ La colonne 'session_token' n'existe PAS!")
            print("   💡 Vous devez ajouter cette colonne à la table")
    
    except Exception as e:
        print(f"   ❌ Erreur: {str(e)}")
    
    print("\n" + "="*80 + "\n")


if __name__ == '__main__':
    test_session_creation()