# config/database.py
import psycopg2
from psycopg2.extras import RealDictCursor
from psycopg2.pool import SimpleConnectionPool
import os
from contextlib import contextmanager
from dotenv import load_dotenv

# Charger les variables d'environnement avec encoding UTF-8
load_dotenv(encoding='utf-8')


class DatabaseConfig:
    """Configuration de la connexion PostgreSQL"""
    
    def __init__(self):
        # Récupérer les variables avec gestion des caractères spéciaux
        host = os.getenv('DB_HOST', 'localhost')
        port = int(os.getenv('DB_PORT', 5436))
        database = os.getenv('DB_NAME', 'chatbot_bancaire')
        user = os.getenv('DB_USER', 'postgres')
        password = os.getenv('DB_PASSWORD', '')
        
        print(f"[DB CONFIG] host={host}, port={port}, database={database}, user={user}")
        
        try:
            # Créer le pool de connexions avec gestion d'encodage
            self.pool = SimpleConnectionPool(
                minconn=1,
                maxconn=20,
                host=host,
                port=port,
                database=database,
                user=user,
                password=password,
                client_encoding='UTF8'
            )
            print("[DB CONFIG] ✅ Pool de connexions créé avec succès")
        except Exception as e:
            print(f"[DB CONFIG] ❌ Erreur de connexion: {str(e)}")
            print(f"[DB CONFIG] Vérifiez vos paramètres de connexion dans .env")
            raise
    
    @contextmanager
    def get_cursor(self, commit=False):
        """Context manager pour gérer les curseurs"""
        conn = None
        cursor = None
        try:
            conn = self.pool.getconn()
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            yield cursor
            if commit:
                conn.commit()
        except Exception as e:
            if conn:
                conn.rollback()
            print(f"[DB ERROR] {str(e)}")
            raise e
        finally:
            if cursor:
                cursor.close()
            if conn:
                self.pool.putconn(conn)
    
    def execute_query(self, query, params=None, fetch=True, commit=False):
        """
        Exécuter une requête SQL.
        
        Args:
            query: Requête SQL à exécuter
            params: Paramètres de la requête
            fetch: Si True, retourne les résultats (pour SELECT)
            commit: Si True, commit la transaction (pour INSERT/UPDATE/DELETE)
        
        Returns:
            Résultats de la requête si fetch=True, sinon rowcount
        """
        # Détection automatique si commit n'est pas explicitement spécifié
        if not commit:
            query_upper = query.strip().upper()
            commit = query_upper.startswith(('INSERT', 'UPDATE', 'DELETE', 'CALL'))
        
        with self.get_cursor(commit=commit) as cursor:
            cursor.execute(query, params)
            if fetch:
                return cursor.fetchall()
            else:
                return cursor.rowcount
    
    def call_function(self, function_name, params=None, commit=False):
        """
        Appeler une fonction PostgreSQL.
        
        Args:
            function_name: Nom de la fonction PostgreSQL
            params: Paramètres à passer à la fonction
            commit: Si True, commit la transaction après l'appel
        
        Returns:
            Résultats retournés par la fonction
        """
        # Déterminer si la fonction modifie des données
        # (creer_session, enregistrer_message, etc.)
        write_functions = [
            'creer_session', 'enregistrer_message', 'effectuer_virement',
            'bloquer_carte', 'creer_alerte_fraude', 'mettre_a_jour_compte'
        ]
        
        # Auto-commit pour les fonctions d'écriture
        if not commit and function_name in write_functions:
            commit = True
        
        if params:
            placeholders = ', '.join(['%s'] * len(params))
            query = f"SELECT * FROM {function_name}({placeholders})"
        else:
            query = f"SELECT * FROM {function_name}()"
        
        with self.get_cursor(commit=commit) as cursor:
            cursor.execute(query, params)
            return cursor.fetchall()
    
    def test_connection(self):
        """Tester la connexion à la base de données"""
        try:
            with self.get_cursor() as cursor:
                cursor.execute("SELECT version()")
                version = cursor.fetchone()
                print(f"[DB CONFIG] ✅ PostgreSQL version: {version['version']}")
                return True
        except Exception as e:
            print(f"[DB CONFIG] ❌ Test de connexion échoué: {str(e)}")
            return False


# Instance globale - avec gestion d'erreur
try:
    db_config = DatabaseConfig()
    # Tester la connexion au démarrage
    db_config.test_connection()
except Exception as e:
    print(f"\n{'='*60}")
    print("❌ ERREUR DE CONNEXION À LA BASE DE DONNÉES")
    print(f"{'='*60}")
    print(f"\nDétails: {str(e)}")
    print("\n💡 Solutions possibles:")
    print("1. Vérifiez que PostgreSQL est démarré")
    print("2. Vérifiez vos paramètres dans le fichier .env")
    print("3. Vérifiez qu'il n'y a pas de caractères spéciaux dans le mot de passe")
    print("4. Essayez de changer le mot de passe PostgreSQL")
    print(f"\n{'='*60}\n")
    raise