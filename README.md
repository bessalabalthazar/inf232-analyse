# INF232 – Application d'analyse de données étudiantes

Application web Flask couvrant l'intégralité du programme INF232 :
collecte de données, statistiques descriptives, régression, PCA,
classification supervisée (KNN) et clustering K-Means.

## Installation

```bash
# 1. Cloner / dézipper le projet
cd inf232_project

# 2. Créer l'environnement virtuel
python -m venv venv

# Windows
venv\Scripts\activate

# Linux / Mac
source venv/bin/activate

# 3. Installer les dépendances
pip install -r requirements.txt

# 4. (Optionnel) Insérer des données de démo
python seed.py

# 5. Lancer l'application
python app.py
```

Accéder à : http://127.0.0.1:5000

## Structure

```
inf232_project/
├── app.py              ← Application Flask principale
├── seed.py             ← Données de démonstration
├── requirements.txt    ← Dépendances Python
├── Procfile            ← Déploiement Render/Railway
├── database.db         ← Base SQLite (créée automatiquement)
└── templates/
    ├── base.html
    ├── index.html        ← Formulaire collecte
    ├── donnees.html      ← Table des données
    ├── dashboard.html    ← Statistiques descriptives
    ├── regression.html   ← Régression simple + multiple
    ├── pca.html          ← PCA
    ├── classification.html ← KNN
    └── clustering.html   ← K-Means
```

## Déploiement en ligne (Render)

1. Créer un dépôt GitHub avec ces fichiers
2. Se connecter sur https://render.com
3. New → Web Service → connecter le dépôt
4. Build Command : `pip install -r requirements.txt`
5. Start Command : `gunicorn app:app`
6. Deploy !

## Ce que ça couvre

| Module | Technique |
|--------|-----------|
| Collecte | Formulaire Flask + SQLite |
| Stats descriptives | Pandas describe(), histogramme, boxplot |
| Régression simple | y = ax + b (Scikit-learn) |
| Régression multiple | β = (XᵀX)⁻¹Xᵀy |
| Réduction dimensionnelle | PCA + scree plot |
| Classification supervisée | KNN (train/test split, accuracy) |
| Classification non supervisée | K-Means + méthode du coude |
| API | JSON endpoint /api/etudiants |
