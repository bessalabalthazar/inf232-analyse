"""
seed.py — Insérer les données de démonstration et le compte par défaut.
Usage : python seed.py
"""
import random
from werkzeug.security import generate_password_hash
from app import app, db, Etudiant, User

NOMS = [
    "Alice K.", "Bruno M.", "Carole N.", "David E.", "Estelle F.",
    "Franck T.", "Grace A.", "Henri B.", "Isabelle C.", "Julien D.",
    "Karine L.", "Lionel P.", "Marie S.", "Nicolas V.", "Olivia W.",
    "Paul Z.", "Rachel U.", "Samuel Q.", "Therese R.", "Ulrich X."
]

random.seed(42)

with app.app_context():
    db.create_all()

    # ── Compte par défaut ──────────────────────────────────────────────────────
    if not User.query.filter_by(email='mbessanorline@gmail.com').first():
        admin = User(
            nom      = 'Mbessa Letono',
            prenom   = 'Norline',
            email    = 'mbessanorline@gmail.com',
            password = generate_password_hash('Norline28'),
            filiere  = 'Informatique',
            niveau   = 'Licence 3'
        )
        db.session.add(admin)
        db.session.commit()
        print("✔ Compte par défaut créé : mbessanorline@gmail.com / Norline28")
    else:
        print("Compte par défaut déjà présent.")

    # ── Données étudiantes ────────────────────────────────────────────────────
    if Etudiant.query.count() == 0:
        for nom in NOMS:
            heures = round(random.uniform(2, 40), 1)
            age    = random.randint(18, 28)
            sexe   = random.choice(['M', 'F'])
            base   = 5 + heures * 0.3 + random.gauss(0, 2)
            moy    = round(max(0, min(20, base)), 1)
            dep    = round(random.uniform(15000, 100000), 0)
            db.session.add(Etudiant(nom=nom, age=age, sexe=sexe,
                                    heures_etude=heures, moyenne=moy, depenses=dep))
        db.session.commit()
        print(f"✔ {len(NOMS)} étudiants insérés.")
    else:
        print("Données étudiantes déjà présentes.")
