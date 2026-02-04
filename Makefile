.PHONY: help install init-db seed train test run clean backup report check

help:
	@echo "📋 Commandes disponibles:"
	@echo ""
	@echo "  make check       - Vérifier l'installation"
	@echo "  make install     - Installer les dépendances"
	@echo "  make init-db     - Initialiser la base de données"
	@echo "  make seed        - Insérer des données de test"
	@echo "  make train       - Entraîner le modèle NLP"
	@echo "  make test        - Lancer les tests"
	@echo "  make run         - Lancer l'application"
	@echo "  make clean       - Nettoyer les fichiers temporaires"
	@echo "  make backup      - Sauvegarder la base de données"
	@echo "  make report      - Générer un rapport d'activité"
	@echo "  make setup       - Installation complète (install + init-db + seed + train)"
	@echo ""

check:
	@echo "🔍 Vérification de l'installation..."
	@python scripts/check_installation.py

install:
	@echo "📦 Installation des dépendances..."
	@pip install -r requirements.txt
	@echo "✅ Installation terminée"

init-db:
	@echo "🗄️  Initialisation de la base de données..."
	@python scripts/init_database.py

seed:
	@echo "🌱 Insertion des données de test..."
	@python scripts/seed_data.py

train:
	@echo "🤖 Entraînement du modèle NLP..."
	@python scripts/train_model.py --test

test:
	@echo "🧪 Lancement des tests..."
	@pytest tests/ -v --cov=. --cov-report=html
	@echo "📊 Rapport de couverture: htmlcov/index.html"

run:
	@echo "🚀 Démarrage de l'application..."
	@python app.py

clean:
	@echo "🧹 Nettoyage..."
	@find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete
	@find . -type f -name "*.pyo" -delete
	@rm -rf .pytest_cache htmlcov .coverage
	@echo "✅ Nettoyage terminé"

backup:
	@echo "💾 Sauvegarde de la base de données..."
	@mkdir -p backups
	@pg_dump -U postgres chatbot_bancaire > backups/backup_$$(date +%Y%m%d_%H%M%S).sql
	@echo "✅ Sauvegarde créée dans backups/"

report:
	@echo "📊 Génération du rapport..."
	@python scripts/generate_report.py 7

setup: check install init-db seed train
	@echo ""
	@echo "✨ Configuration complète terminée!"
	@echo ""
	@echo "🚀 Pour démarrer: make run"

.SILENT: help