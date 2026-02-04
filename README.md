# Bankbot - Chatbot Bancaire Intelligent

Un chatbot bancaire intelligent utilisant le traitement du langage naturel (NLP) pour automatiser le support client dans le secteur financier.

## Table des matières

- [À propos](#à-propos)
- [Fonctionnalités](#fonctionnalités)
- [Architecture](#architecture)
- [Technologies](#technologies)
- [Installation](#installation)
- [Configuration](#configuration)
- [Utilisation](#utilisation)
- [Scripts Utilitaires](#scripts-utilitaires)
- [Performance](#performance)
- [Captures d'écran](#captures-décran)
- [Licence](#licence)
- [Auteur](#auteur)

## À propos

Ce projet présente la conception, le développement et l'évaluation d'un chatbot bancaire intelligent destiné à automatiser le support client dans le secteur financier. Développé dans le cadre de la formation en Licence 3 Analyse de Données à l'Université Virtuelle du Burkina Faso.

Face à la croissance rapide du secteur bancaire en Afrique de l'Ouest et l'augmentation exponentielle des demandes de support client, ce projet propose une solution innovante basée sur l'intelligence artificielle et le traitement du langage naturel (NLP).

### Contexte

Au Burkina Faso et dans l'espace UEMOA, les banques locales manquent de solutions pour :
- Automatiser le service client en français
- Simuler des scénarios de détection de fraude
- Analyser les comportements transactionnels des clients

## Fonctionnalités

### Pour les Clients
- **Chat Intelligent** : Conversations en langage naturel en français
- **Consultation de Solde** : Vérification instantanée du solde bancaire
- **Historique des Transactions** : Consultation détaillée des opérations
- **Virements** : Assistance pour effectuer des virements
- **Détection de Fraude** : Signalement et protection proactive contre les fraudes
- **Blocage de Carte** : Blocage immédiat en cas de perte ou vol
- **Contact Conseiller** : Mise en relation avec un conseiller humain
- **Système de Feedback** : Évaluation de la satisfaction client

### Pour les Administrateurs
- **Dashboard Analytique** : Vue d'ensemble des métriques clés
- **Statistiques en Temps Réel** : Suivi des conversations et performances
- **Analyse de Précision** : Évaluation des intentions détectées
- **Gestion des Feedbacks** : Analyse de la satisfaction client (NPS)
- **Monitoring des Fraudes** : Tableau de bord des alertes de sécurité

### Capacités NLP
- **8 Catégories d'Intentions** : Classification précise des demandes
- **Extraction d'Entités** : Montants, numéros de compte, dates, etc.
- **Détection de Sentiment** : Analyse émotionnelle et urgence
- **Traitement du Français** : Optimisé pour le français avec corrections orthographiques
- **Apprentissage Continu** : Amélioration via feedback utilisateur

## Architecture

Le projet suit une **architecture en couches** avec séparation claire des responsabilités :

```
┌─────────────────────────────────────────────────────────────┐
│                    COUCHE PRÉSENTATION                       │
│         HTML/CSS │ JavaScript │ Jinja2 Templates            │
└─────────────────────────────────────────────────────────────┘
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                      COUCHE API (Routes)                     │
│    auth_routes │ chat_routes │ feedback │ analytics         │
└─────────────────────────────────────────────────────────────┘
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    COUCHE MÉTIER (Services)                  │
│  ChatService │ FeedbackService │ AnalyticsService            │
│                                                               │
│                    ┌─────────────────────┐                   │
│                    │   MOTEUR NLP        │                   │
│                    │  • NLPEngine        │                   │
│                    │  • IntentClassifier │                   │
│                    │  • EntityExtractor  │                   │
│                    │  • Preprocessor     │                   │
│                    └─────────────────────┘                   │
└─────────────────────────────────────────────────────────────┘
                              ▼
┌─────────────────────────────────────────────────────────────┐
│              COUCHE ACCÈS DONNÉES (Repositories)             │
│         ChatbotRepository │ FraudRepository                  │
└─────────────────────────────────────────────────────────────┘
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                  COUCHE DONNÉES (Models)                     │
│    Session │ Message │ Compte │ Transaction │ Fraude        │
└─────────────────────────────────────────────────────────────┘
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                   BASE DE DONNÉES PostgreSQL                 │
└─────────────────────────────────────────────────────────────┘
```

### Structure du Projet

```
chatbot_bancaire/
│
├── config/                     # Configuration système
│   ├── database.py            # Pool connexions PostgreSQL
│   └── settings.py            # Paramètres application
│
├── data/                       # Données NLP
│   ├── intents/               # 9 intentions (JSON)
│   ├── entities/              # Définitions entités (Regex)
│   └── stopwords/             # Mots vides français
│
├── nlp/                        # MOTEUR NLP
│   ├── nlp_engine.py          # Orchestrateur principal
│   ├── intent_classifier.py   # Classification TF-IDF
│   ├── entity_extractor.py    # Extraction entités (Regex)
│   └── preprocessor.py        # Prétraitement texte
│
├── models/                     # Modèles de données
│   └── database_models.py     # ORM simplifié
│
├── repositories/               # Accès données
│   ├── chatbot_repository.py  # Logique conversations
│   └── fraud_repository.py    # Logique fraude
│
├── services/                   # Logique métier
│   ├── chat_service.py        # Service conversation
│   ├── feedback_service.py    # Service satisfaction
│   ├── analytics_service.py   # Service analytics
│   └── fraud_detection_service.py
│
├── routes/                     # API REST
│   ├── auth_routes.py         # Authentification
│   ├── chat_routes.py         # Endpoints chatbot
│   ├── feedback_routes.py     # Endpoints feedback
│   └── analytics_routes.py    # Endpoints analytics
│
├── scripts/                    # SCRIPTS UTILITAIRES
│   ├── train_model.py         # Entraînement modèle
│   ├── load_intents.py        # Chargement données
│   ├── seed_data.py           # Génération données test
│   └── ... (20+ scripts)
│
├── static/                     # Fichiers statiques
│   ├── css/                   # Styles
│   ├── js/                    # JavaScript client
│   └── images/                # Assets
│
├── templates/                  # Templates HTML
│   ├── index.html             # Interface chatbot
│   ├── admin_dashboard.html   # Dashboard admin
│   └── feedback_dashboard.html
│
├── tests/                      # Tests automatisés
│   ├── test_nlp_accuracy.py   # Tests NLP
│   └── test_chat.py           # Tests API
│
└── app.py                      # Point d'entrée Flask
```

## Technologies

| Couche | Technologies |
|--------|-------------|
| **Backend** | Python 3.9+, Flask 2.3 |
| **Base de données** | PostgreSQL 18.1 |
| **NLP** | TF-IDF (custom), Regex, NLTK concepts |
| **Frontend** | HTML5, CSS3, JavaScript ES6+ |
| **Sécurité** | Flask-Session, bcrypt, CORS |
| **Monitoring** | Logging personnalisé, Analytics DB |

### Méthodologie NLP : TF-IDF

**Approche** : Term Frequency - Inverse Document Frequency

**Principe** :
- Convertir chaque texte en vecteur numérique
- Mesurer l'importance de chaque mot dans un document par rapport au corpus

**Formule** :
```
TF-IDF(mot, document) = TF(mot, document) × IDF(mot)

où :
TF  = (Nombre d'occurrences du mot) / (Total mots dans le document)
IDF = log(Nombre total de documents / Nombre documents contenant le mot)
```

**Avantages** :
- Simple et efficace
- Pas besoin de GPU
- Interprétable
- Rapide en production

## Installation

### Prérequis

- Python 3.9+
- PostgreSQL 18.1+
- pip (gestionnaire de paquets Python)

### Étapes

1. **Télécharger le projet**
```bash
# Extraire le projet dans un dossier
cd chatbot-bancaire
```

2. **Créer un environnement virtuel**
```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux/Mac
source .venv/bin/activate
```

3. **Installer les dépendances**
```bash
pip install -r Requirements.txt
```

4. **Configurer PostgreSQL**
```bash
# Créer la base de données
createdb chatbot_bancaire

# Exécuter les scripts d'initialisation
python scripts/init_database.py
```

5. **Configurer les variables d'environnement**
```bash
# Copier le fichier d'exemple
cp .env.example .env

# Éditer le fichier .env avec vos configurations
nano .env
```

## Configuration

### Fichier `.env`

```env
# Base de données
DB_HOST=localhost
DB_PORT=5432
DB_NAME=chatbot_bancaire
DB_USER=postgres
DB_PASSWORD=votre_mot_de_passe

# Flask
FLASK_APP=app.py
FLASK_ENV=development
SECRET_KEY=votre_clé_secrète_très_sécurisée

# Session
SESSION_TYPE=filesystem
SESSION_PERMANENT=False
PERMANENT_SESSION_LIFETIME=3600
```

### Initialisation des Données

```bash
# Charger les intentions NLP
python scripts/load_intents.py

# Entraîner le modèle
python scripts/train_model.py

# Générer des données de test
python scripts/seed_data.py

# Créer un administrateur
python scripts/create_admin.py
```

## Utilisation

### Démarrer l'application

```bash
# Mode développement
python app.py

# Ou avec Flask
flask run
```

L'application sera accessible à : `http://localhost:5000`

### Comptes par défaut

**Client** :
- Email : `test@example.com`
- Mot de passe : `password123`

**Administrateur** :
- Email : `admin@bankbot.com`
- Mot de passe : `admin123`

### Utilisation du Chatbot

1. **Se connecter** avec vos identifiants
2. **Démarrer une conversation** dans l'interface chat
3. **Exemples de questions** :
   - "Bonjour"
   - "Quel est mon solde ?"
   - "Voir mes transactions"
   - "Faire un virement"
   - "J'ai une fraude sur mon compte"
   - "Bloquer ma carte"

## Scripts Utilitaires

### Scripts d'Entraînement

```bash
# Entraîner le modèle NLP
python scripts/train_model.py

# Tester la précision
python tests/test_nlp_accuracy.py
```

### Scripts d'Analyse

```bash
# Analyser les feedbacks
python scripts/analyze_feedback.py

# Générer un rapport
python scripts/generate_report.py

# Exporter les conversations
python scripts/export_conversations.py
```

### Scripts de Maintenance

```bash
# Nettoyer les anciennes sessions
python scripts/clean_old_sessions.py

# Vérifier la base de données
python scripts/check_and_fix_db.py

# Réinitialiser le mot de passe admin
python scripts/reset_admin_password.py
```

## Performance

### Résultats NLP

| Métrique | Valeur | Objectif |
|----------|--------|----------|
| **Précision Globale** | 85.0% | ≥ 80% (Atteint) |
| **Vocabulaire** | 438 mots | - |
| **Patterns d'Entraînement** | 270 | - |
| **Intentions** | 9 | - |

**Analyse** :
- Dépassement de l'objectif de +5 points
- Performance excellente avec vocabulaire limité
- Robustesse sur 270 patterns d'entraînement

### Intentions Supportées

1. **Salutations** - Accueil et politesse
2. **Consulter Solde** - Vérification du solde
3. **Historique Transactions** - Consultation des opérations
4. **Virement** - Transfert d'argent
5. **Signaler Fraude** - Alerte de sécurité
6. **Bloquer Carte** - Blocage de carte bancaire
7. **Contacter Conseiller** - Support humain
8. **Aide Générale** - Assistance générale
9. **Au Revoir** - Clôture de conversation

## Captures d'écran

### Landing Page

![Landing Page](Captures%20d'écran/Capture%20d'écran%202025-12-07%20133116.png)
*Page d'accueil de l'application Bankbot*

### Authentification

**Connexion Client**

![Login Client](Captures%20d'écran/Capture%20d'écran%202025-12-07%20133214.png)
*Interface de connexion pour les clients*

**Connexion Administrateur**

![Login Admin](Captures%20d'écran/Capture%20d'écran%202025-12-07%20133303.png)
*Interface de connexion pour les administrateurs*

### Interface Client - Chatbot

![Interface Chatbot 1](Captures%20d'écran/Capture%20d'écran%202025-12-07%20130450.png)
*Interface de conversation avec le chatbot*

![Interface Chatbot 2](Captures%20d'écran/Capture%20d'écran%202025-12-07%20130507.png)
*Exemple de conversation client*

### Interface Administrateur

**Dashboard Principal**

![Dashboard Admin 1](Captures%20d'écran/Capture%20d'écran%202025-12-07%20125948.png)
*Vue d'ensemble du tableau de bord administrateur*

![Dashboard Admin 2](Captures%20d'écran/Capture%20d'écran%202025-12-07%20125735.png)
*Métriques et statistiques détaillées*

![Dashboard Admin 3](Captures%20d'écran/Capture%20d'écran%202025-12-07%20125916.png)
*Analyse des performances*

![Dashboard Admin 4](Captures%20d'écran/Capture%20d'écran%202025-12-07%20125934.png)
*Suivi des conversations*

![Dashboard Admin 5](Captures%20d'écran/Capture%20d'écran%202025-12-07%20125757.png)
*Statistiques avancées*

**Interface de Discussion Admin**

![Chat Admin](Captures%20d'écran/Capture%20d'écran%202025-12-07%20125848.png)
*Interface de gestion des conversations côté administrateur*

### Analytics et Graphiques

![Graphique 1](Captures%20d'écran/Capture%20d'écran%202025-12-07%20125617.png)
*Graphiques analytiques - Vue 1*

![Graphique 2](Captures%20d'écran/Capture%20d'écran%202025-12-07%20125651.png)
*Graphiques analytiques - Vue 2*

![Graphique 3](Captures%20d'écran/Capture%20d'écran%202025-12-07%20125644.png)
*Graphiques analytiques - Vue 3*

![Graphique 4](Captures%20d'écran/Capture%20d'écran%202025-12-07%20130045.png)
*Graphiques analytiques - Vue 4*

![Graphique 5](Captures%20d'écran/Capture%20d'écran%202025-12-07%20125629.png)
*Graphiques analytiques - Vue 5*

> Consultez le dossier `Captures d'écran` pour voir toutes les images en haute résolution

## Sécurité

- **Authentification** : Système de login sécurisé avec bcrypt
- **Sessions** : Gestion de sessions Flask sécurisées
- **Détection de Fraude** : Score composite multi-critères
- **Validation** : Validation des entrées utilisateur
- **Audit** : Journalisation complète des actions

## Roadmap

### Version 1.1 (À venir)
- [ ] Support multilingue (Anglais, Mooré, Dioula)
- [ ] Intégration d'API de paiement mobile
- [ ] Application mobile (React Native)
- [ ] Chatbot vocal (Speech-to-Text)

### Version 1.2 (Futur)
- [ ] Modèle NLP avec Transformers (BERT)
- [ ] Recommandations personnalisées
- [ ] Dashboard prédictif avancé
- [ ] Intégration bancaire réelle

## Licence

Ce projet est sous licence MIT. Voir le fichier [LICENSE](LICENSE) pour plus de détails.

## Auteur

**Nonguierma Wend Kuni Fabrice Ezékiel**

- Étudiant en Licence 3 Analyse de Données
- Université Virtuelle du Burkina Faso
- Email : [fabrice.nonguierma63@gmail.com](mailto:fabrice.nonguierma63@gmail.com)

**Année Académique** : 2024-2025

## Remerciements

- Université Virtuelle du Burkina Faso pour l'encadrement
- La communauté Flask et PostgreSQL
- Tous les contributeurs au projet

---

<p align="center">
  Développé au Burkina Faso
  <br>
  <strong>Bankbot</strong> - Votre assistant bancaire intelligent 24/7
</p>

<p align="center">
  <a href="#à-propos">À propos</a> •
  <a href="#fonctionnalités">Fonctionnalités</a> •
  <a href="#installation">Installation</a> •
  <a href="#utilisation">Utilisation</a>
</p>
