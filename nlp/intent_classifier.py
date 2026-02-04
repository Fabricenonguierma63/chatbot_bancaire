# nlp/intent_classifier.py
import numpy as np
from typing import List, Tuple, Dict
from collections import Counter
import math
from config.database import db_config

class IntentClassifier:
    """Classificateur d'intentions basé sur TF-IDF"""
    
    def __init__(self, preprocessor):
        self.preprocessor = preprocessor
        self.vocabulary = {}
        self.idf_scores = {}
        self.intent_vectors = {}
        
        # Charger le modèle
        try:
            self.charger_modele()
        except Exception as e:
            print(f"⚠️  Erreur lors du chargement du modèle NLP: {str(e)}")
            print("💡 Le chatbot fonctionnera en mode dégradé")
            # Initialiser avec des valeurs par défaut
            self.vocabulary = {}
            self.idf_scores = {}
            self.intent_vectors = {}
    
    def charger_modele(self):
        """Charger le vocabulaire et les vecteurs d'intentions depuis la BDD"""
        print("🤖 Chargement du modèle NLP...")
        
        # Charger le vocabulaire
        query_vocab = "SELECT mot, idf_score FROM vocabulaire WHERE idf_score IS NOT NULL"
        try:
            vocab_data = db_config.execute_query(query_vocab)
            
            if not vocab_data or len(vocab_data) == 0:
                print("⚠️  Aucun vocabulaire trouvé. Utilisez: python scripts/train_model.py")
                return
            
            for idx, row in enumerate(vocab_data):
                self.vocabulary[row['mot']] = idx
                self.idf_scores[row['mot']] = float(row['idf_score'])
            
            print(f"✅ Vocabulaire chargé: {len(self.vocabulary)} mots")
        except Exception as e:
            print(f"⚠️  Erreur de chargement du vocabulaire: {str(e)}")
            return
        
        # Charger les patterns d'entraînement pour chaque intention
        query_patterns = """
        SELECT i.nom_intention, p.texte_pattern, p.poids
        FROM intentions i
        JOIN patterns_entrainement p ON i.intention_id = p.intention_id
        WHERE i.active = TRUE
        """
        try:
            patterns_data = db_config.execute_query(query_patterns)
            
            if not patterns_data or len(patterns_data) == 0:
                print("⚠️  Aucun pattern trouvé. Utilisez: python scripts/load_intents.py")
                return
            
            # Grouper par intention
            patterns_par_intention = {}
            for row in patterns_data:
                intention = row['nom_intention']
                if intention not in patterns_par_intention:
                    patterns_par_intention[intention] = []
                patterns_par_intention[intention].append({
                    'texte': row['texte_pattern'],
                    'poids': float(row['poids'])
                })
            
            # Calculer le vecteur moyen pour chaque intention
            for intention, patterns in patterns_par_intention.items():
                vectors = []
                for pattern in patterns:
                    vec = self.text_to_vector(pattern['texte'])
                    # Pondérer par le poids du pattern
                    vec = vec * pattern['poids']
                    vectors.append(vec)
                
                # Vecteur moyen
                if vectors:
                    self.intent_vectors[intention] = np.mean(vectors, axis=0)
            
            print(f"✅ Intentions chargées: {len(self.intent_vectors)}")
        except Exception as e:
            print(f"⚠️  Erreur de chargement des patterns: {str(e)}")
    
    def text_to_vector(self, texte: str) -> np.ndarray:
        """Convertir un texte en vecteur TF-IDF"""
        # Si pas de vocabulaire, retourner un vecteur vide
        if not self.vocabulary:
            return np.zeros(1)
        
        # Prétraiter le texte
        tokens = self.preprocessor.pretraiter(texte)
        
        # Calculer TF (Term Frequency)
        tf = Counter(tokens)
        total_tokens = len(tokens) if tokens else 1
        
        # Créer le vecteur
        vector = np.zeros(len(self.vocabulary))
        
        for token, count in tf.items():
            if token in self.vocabulary:
                idx = self.vocabulary[token]
                # TF-IDF = TF * IDF
                tf_score = count / total_tokens
                idf_score = self.idf_scores.get(token, 0)
                vector[idx] = tf_score * idf_score
        
        # Normaliser le vecteur
        norm = np.linalg.norm(vector)
        if norm > 0:
            vector = vector / norm
        
        return vector
    
    def cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """Calculer la similarité cosinus entre deux vecteurs"""
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)
    
    def predict(self, texte: str, top_k: int = 3) -> List[Tuple[str, float]]:
        """Prédire l'intention d'un texte"""
        # Si pas d'intentions chargées, retourner vide
        if not self.intent_vectors:
            print("⚠️  Aucune intention disponible")
            return []
        
        # Convertir le texte en vecteur
        text_vector = self.text_to_vector(texte)
        
        # Calculer la similarité avec chaque intention
        similarities = []
        for intention, intent_vector in self.intent_vectors.items():
            similarity = self.cosine_similarity(text_vector, intent_vector)
            similarities.append((intention, similarity))
        
        # Trier par similarité décroissante
        similarities.sort(key=lambda x: x[1], reverse=True)
        
        # Retourner les top_k résultats
        return similarities[:top_k]
    
    def entrainer(self):
        """Réentraîner le modèle avec les nouvelles données"""
        # Recalculer les scores IDF
        db_config.call_function('calculer_idf_scores')
        
        # Recharger le modèle
        self.charger_modele()
        
        return True