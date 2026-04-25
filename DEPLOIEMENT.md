# Guide de déploiement — INF232 sur Render.com

## Vue d'ensemble

GitHub (code) → Render (hébergement gratuit) → Lien public à envoyer au prof

---

## ÉTAPE 1 — Installer Git (si pas déjà fait)

Télécharger : https://git-scm.com/download/win  
Vérifier l'installation :
```bash
git --version
```

---

## ÉTAPE 2 — Créer un compte GitHub

1. Aller sur https://github.com
2. Cliquer **Sign up**
3. Choisir le plan **Free**
4. Confirmer l'email

---

## ÉTAPE 3 — Créer le dépôt GitHub

1. Se connecter à GitHub
2. Cliquer le **+** en haut à droite → **New repository**
3. Nom : `inf232-analyse` (ou ce que tu veux)
4. Visibilité : **Public** (obligatoire pour Render gratuit)
5. **NE PAS** cocher "Add README"
6. Cliquer **Create repository**

---

## ÉTAPE 4 — Pousser le code sur GitHub

Dans le terminal, dans le dossier `inf232_project/` :

```bash
git init
git add .
git commit -m "Initial commit - INF232 Application"
git branch -M main
git remote add origin https://github.com/TON_USERNAME/inf232-analyse.git
git push -u origin main
```

Remplace `TON_USERNAME` par ton nom d'utilisateur GitHub.

> Si Git demande un login, utilise ton email GitHub et un **token** :
> GitHub → Settings → Developer settings → Personal access tokens → Generate new token (classic)
> Coche "repo" → Generate → Copie le token et colle-le comme mot de passe

---

## ÉTAPE 5 — Créer un compte Render

1. Aller sur https://render.com
2. Cliquer **Get Started for Free**
3. S'inscrire avec **GitHub** (recommandé — ça lie automatiquement)

---

## ÉTAPE 6 — Déployer sur Render

1. Dans le Dashboard Render → **New +** → **Web Service**
2. Cliquer **Connect a repository**
3. Sélectionner ton dépôt `inf232-analyse`
4. Render détecte automatiquement Python

Remplir les champs :
- **Name** : `inf232-analyse`
- **Region** : Frankfurt EU (le plus proche)
- **Branch** : `main`
- **Build Command** : `pip install -r requirements.txt`
- **Start Command** : `gunicorn app:app`
- **Instance Type** : **Free**

5. Cliquer **Create Web Service**

Render lance le build (3-5 minutes la première fois).

---

## ÉTAPE 7 — Configurer la variable SECRET_KEY

Dans Render → ton service → **Environment** :

| Key | Value |
|-----|-------|
| `SECRET_KEY` | (génère une chaîne aléatoire longue, ex : `inf232-norline-2026-xK9mP2qL`) |

Cliquer **Save Changes** → le service redémarre.

---

## ÉTAPE 8 — Récupérer le lien

Ton URL sera du type :
```
https://inf232-analyse.onrender.com
```

C'est ce lien que tu envoies au prof.

---

## Mises à jour après modification du code

À chaque modification :
```bash
git add .
git commit -m "Description de la modification"
git push
```

Render redéploie automatiquement en 2-3 minutes.

---

## ⚠️ Point important : Base de données sur Render

Render Free utilise un **disque éphémère** — la base SQLite se réinitialise à chaque redéploiement.

**Solutions :**

### Option A (la plus simple pour un TP)
Lancer `seed.py` localement, puis utiliser l'app en ligne pour ajouter des données AVANT la démo au prof. Les données survivent tant qu'il n'y a pas de redéploiement.

### Option B (robuste, recommandée si tu veux des données permanentes)
Ajouter une base PostgreSQL gratuite :
1. Render → **New +** → **PostgreSQL** (Free)
2. Copier la **Internal Database URL**
3. Dans ton service → Environment → Ajouter :
   ```
   DATABASE_URL = postgresql://...url copiée...
   ```
4. Dans `app.py`, remplacer :
   ```python
   app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///database.db')
   ```
   Et ajouter en haut :
   ```python
   import os
   ```

---

## Résumé des commandes Git

```bash
# Initialiser (une seule fois)
git init
git remote add origin https://github.com/USERNAME/inf232-analyse.git

# À chaque modification
git add .
git commit -m "Message"
git push

# Vérifier l'état
git status
git log --oneline
```
