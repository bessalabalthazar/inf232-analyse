from flask import (Flask, render_template, request, redirect,
                   url_for, jsonify, send_file, flash)
from flask_sqlalchemy import SQLAlchemy
from flask_login import (LoginManager, UserMixin, login_user,
                         logout_user, login_required, current_user)
from werkzeug.security import generate_password_hash, check_password_hash
import pandas as pd
import numpy as np
import base64, io, os
import openpyxl
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, mean_squared_error, r2_score

# ─── Config ────────────────────────────────────────────────────────────────────

app = Flask(__name__)
app.config['SECRET_KEY']                  = os.environ.get('SECRET_KEY', 'inf232-secret-key-change-in-prod')
app.config['SQLALCHEMY_DATABASE_URI']     = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db           = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view        = 'login'
login_manager.login_message     = 'Veuillez vous connecter pour accéder à cette page.'
login_manager.login_message_category = 'warning'

PER_PAGE = 10

# ─── Modèles ───────────────────────────────────────────────────────────────────

class User(UserMixin, db.Model):
    id         = db.Column(db.Integer, primary_key=True)
    nom        = db.Column(db.String(100), nullable=False)
    prenom     = db.Column(db.String(100), nullable=False)
    email      = db.Column(db.String(150), unique=True, nullable=False)
    password   = db.Column(db.String(256), nullable=False)
    filiere    = db.Column(db.String(100), nullable=True)
    niveau     = db.Column(db.String(50), nullable=True)
    created_at = db.Column(db.DateTime, default=db.func.now())

class Etudiant(db.Model):
    id           = db.Column(db.Integer, primary_key=True)
    nom          = db.Column(db.String(100), nullable=True)
    age          = db.Column(db.Integer, nullable=False)
    sexe         = db.Column(db.String(10), nullable=False)
    heures_etude = db.Column(db.Float, nullable=False)
    moyenne      = db.Column(db.Float, nullable=False)
    depenses     = db.Column(db.Float, nullable=False)

    def to_dict(self):
        return {'id': self.id, 'nom': self.nom, 'age': self.age,
                'sexe': self.sexe, 'heures_etude': self.heures_etude,
                'moyenne': self.moyenne, 'depenses': self.depenses}

with app.app_context():
    db.create_all()
    # Compte par défaut créé automatiquement au premier lancement
    from werkzeug.security import generate_password_hash
    if not User.query.filter_by(email='mbessanorline@gmail.com').first():
        default_user = User(
            nom      = 'Mbessa Letono',
            prenom   = 'Norline',
            email    = 'mbessanorline@gmail.com',
            password = generate_password_hash('Norline28'),
            filiere  = 'Informatique',
            niveau   = 'Licence 3'
        )
        db.session.add(default_user)
        db.session.commit()

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ─── Utilitaires ───────────────────────────────────────────────────────────────

def fig_to_base64(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format='png', bbox_inches='tight', dpi=100,
                facecolor='#0f172a', edgecolor='none')
    buf.seek(0)
    b64 = base64.b64encode(buf.read()).decode('utf-8')
    plt.close(fig)
    return b64

def get_dataframe():
    rows = Etudiant.query.all()
    return None if not rows else pd.DataFrame([e.to_dict() for e in rows])

def paginate_list(items, page, per_page=PER_PAGE):
    total = len(items)
    pages = max(1, (total + per_page - 1) // per_page)
    page  = max(1, min(page, pages))
    start = (page - 1) * per_page
    return items[start:start + per_page], pages, page

def niveau_label(moyenne):
    if moyenne < 10: return 'Faible'
    if moyenne < 12: return 'Passable'
    if moyenne < 14: return 'Assez Bien'
    if moyenne < 16: return 'Bien'
    if moyenne < 18: return 'Très Bien'
    return 'Excellent'

# ─── Auth ──────────────────────────────────────────────────────────────────────

@app.route('/inscription', methods=['GET', 'POST'])
def inscription():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    if request.method == 'POST':
        nom    = request.form.get('nom', '').strip()
        prenom = request.form.get('prenom', '').strip()
        email  = request.form.get('email', '').strip().lower()
        mdp    = request.form.get('password', '')
        mdp2   = request.form.get('password2', '')
        filiere = request.form.get('filiere', '').strip()
        niv     = request.form.get('niveau', '').strip()

        if not nom or not prenom or not email or not mdp:
            flash('Tous les champs obligatoires doivent être remplis.', 'danger')
        elif mdp != mdp2:
            flash('Les mots de passe ne correspondent pas.', 'danger')
        elif len(mdp) < 6:
            flash('Le mot de passe doit contenir au moins 6 caractères.', 'danger')
        elif User.query.filter_by(email=email).first():
            flash('Un compte existe déjà avec cet email.', 'danger')
        else:
            user = User(nom=nom, prenom=prenom, email=email,
                        password=generate_password_hash(mdp),
                        filiere=filiere or None, niveau=niv or None)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash(f'Bienvenue {prenom} ! Votre compte a été créé.', 'success')
            return redirect(url_for('index'))
    return render_template('inscription.html')

@app.route('/connexion', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        mdp   = request.form.get('password', '')
        user  = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, mdp):
            login_user(user, remember=request.form.get('remember') == 'on')
            flash(f'Connexion réussie. Bienvenue {user.prenom} !', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('index'))
        flash('Email ou mot de passe incorrect.', 'danger')
    return render_template('login.html')

@app.route('/deconnexion')
@login_required
def logout():
    logout_user()
    flash('Vous avez été déconnecté.', 'info')
    return redirect(url_for('login'))

@app.route('/profil', methods=['GET', 'POST'])
@login_required
def profil():
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'update':
            current_user.nom     = request.form.get('nom', '').strip() or current_user.nom
            current_user.prenom  = request.form.get('prenom', '').strip() or current_user.prenom
            current_user.filiere = request.form.get('filiere', '').strip() or None
            current_user.niveau  = request.form.get('niveau', '').strip() or None
            db.session.commit()
            flash('Profil mis à jour avec succès.', 'success')
        elif action == 'password':
            old = request.form.get('old_password', '')
            new = request.form.get('new_password', '')
            new2 = request.form.get('new_password2', '')
            if not check_password_hash(current_user.password, old):
                flash('Ancien mot de passe incorrect.', 'danger')
            elif new != new2:
                flash('Les nouveaux mots de passe ne correspondent pas.', 'danger')
            elif len(new) < 6:
                flash('Le nouveau mot de passe doit contenir au moins 6 caractères.', 'danger')
            else:
                current_user.password = generate_password_hash(new)
                db.session.commit()
                flash('Mot de passe modifié avec succès.', 'success')
        return redirect(url_for('profil'))

    total_etudiants = Etudiant.query.count()
    total_users     = User.query.count()
    return render_template('profil.html',
        total_etudiants=total_etudiants, total_users=total_users)

# ─── Accueil ───────────────────────────────────────────────────────────────────

@app.route('/')
@login_required
def index():
    count = Etudiant.query.count()
    return render_template('index.html', count=count)

# ─── Ajouter ───────────────────────────────────────────────────────────────────

@app.route('/ajouter', methods=['POST'])
@login_required
def ajouter():
    try:
        e = Etudiant(
            nom          = request.form.get('nom', '').strip() or None,
            age          = int(request.form['age']),
            sexe         = request.form['sexe'],
            heures_etude = float(request.form['heures_etude']),
            moyenne      = float(request.form['moyenne']),
            depenses     = float(request.form['depenses'])
        )
        db.session.add(e); db.session.commit()
        flash('Étudiant ajouté avec succès.', 'success')
    except Exception as ex:
        flash(f'Erreur : {ex}', 'danger')
    return redirect(url_for('index'))

# ─── Données paginées ──────────────────────────────────────────────────────────

@app.route('/donnees')
@login_required
def donnees():
    page     = request.args.get('page', 1, type=int)
    all_rows = Etudiant.query.order_by(Etudiant.id).all()
    items, total_pages, page = paginate_list(all_rows, page)
    return render_template('donnees.html',
        etudiants=items, page=page, total_pages=total_pages, total=len(all_rows))

# ─── Modifier ──────────────────────────────────────────────────────────────────

@app.route('/modifier/<int:id>', methods=['GET', 'POST'])
@login_required
def modifier(id):
    e = Etudiant.query.get_or_404(id)
    if request.method == 'POST':
        try:
            e.nom          = request.form.get('nom', '').strip() or None
            e.age          = int(request.form['age'])
            e.sexe         = request.form['sexe']
            e.heures_etude = float(request.form['heures_etude'])
            e.moyenne      = float(request.form['moyenne'])
            e.depenses     = float(request.form['depenses'])
            db.session.commit()
            flash('Enregistrement modifié.', 'success')
        except Exception as ex:
            flash(f'Erreur : {ex}', 'danger')
        return redirect(url_for('donnees'))
    return render_template('modifier.html', e=e)

# ─── Supprimer ─────────────────────────────────────────────────────────────────

@app.route('/supprimer/<int:id>')
@login_required
def supprimer(id):
    e = Etudiant.query.get_or_404(id)
    db.session.delete(e); db.session.commit()
    flash('Enregistrement supprimé.', 'info')
    return redirect(url_for('donnees'))

# ─── Export Excel ──────────────────────────────────────────────────────────────

@app.route('/export/excel')
@login_required
def export_excel():
    rows = Etudiant.query.order_by(Etudiant.id).all()
    if not rows:
        return redirect(url_for('donnees'))
    wb = openpyxl.Workbook()
    ws = wb.active; ws.title = "Etudiants INF232"
    hfill = PatternFill("solid", fgColor="6366F1")
    hfont = Font(bold=True, color="FFFFFF", size=11)
    afill = PatternFill("solid", fgColor="1E293B")
    nfill = PatternFill("solid", fgColor="0F172A")
    thin  = Side(style='thin', color="334155")
    brd   = Border(left=thin, right=thin, top=thin, bottom=thin)
    ctr   = Alignment(horizontal='center', vertical='center')
    heads = ['ID','Nom','Age','Sexe','Heures/sem','Moyenne','Depenses (FCFA)','Niveau']
    widths= [6,22,8,8,14,12,20,15]
    for ci,(h,w) in enumerate(zip(heads,widths),1):
        c=ws.cell(row=1,column=ci,value=h); c.fill=hfill; c.font=hfont
        c.border=brd; c.alignment=ctr
        ws.column_dimensions[c.column_letter].width=w
    ws.row_dimensions[1].height=22
    ncolors={'Faible':'EF4444','Passable':'F97316','Assez Bien':'EAB308',
             'Bien':'10B981','Tres Bien':'06B6D4','Excellent':'6366F1'}
    for ri,e in enumerate(rows,2):
        niv=niveau_label(e.moyenne)
        vals=[e.id,e.nom or '-',e.age,e.sexe,e.heures_etude,e.moyenne,e.depenses,niv]
        fill=afill if ri%2==0 else nfill
        for ci,val in enumerate(vals,1):
            c=ws.cell(row=ri,column=ci,value=val); c.border=brd; c.alignment=ctr
            c.font=Font(color="E2E8F0",size=10); c.fill=fill
            if ci==8:
                nk=niv.replace('è','e').replace('é','e').replace('ê','e').replace(' ','_')
                nk=niv.replace('è','e').replace('é','e').replace('ê','e')
                c.font=Font(bold=True,color=ncolors.get(nk,'E2E8F0'),size=10)
    ws.freeze_panes="A2"
    buf=io.BytesIO(); wb.save(buf); buf.seek(0)
    return send_file(buf,as_attachment=True,download_name='etudiants_inf232.xlsx',
                     mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

# ─── Dashboard ─────────────────────────────────────────────────────────────────

@app.route('/dashboard')
@login_required
def dashboard():
    df = get_dataframe()
    if df is None:
        return render_template('dashboard.html', erreur="Aucune donnée disponible.")
    desc = df[['age','heures_etude','moyenne','depenses']].describe().round(2).to_dict()

    def mk(figsize=(6,4)):
        fig,ax=plt.subplots(figsize=figsize,facecolor='#0f172a'); ax.set_facecolor('#1e293b'); return fig,ax
    def sp(ax):
        ax.tick_params(colors='#94a3b8')
        for s in ax.spines.values(): s.set_edgecolor('#334155')

    fig,ax=mk()
    ax.hist(df['moyenne'],bins=10,color='#6366f1',edgecolor='#818cf8',alpha=0.85)
    ax.set_title('Distribution des moyennes',color='white',fontsize=13)
    ax.set_xlabel('Moyenne',color='#94a3b8'); ax.set_ylabel('Fréquence',color='#94a3b8'); sp(ax)
    hist_b64=fig_to_base64(fig)

    fig,ax=mk()
    colors=['#f472b6' if sx=='F' else '#38bdf8' for sx in df['sexe']]
    ax.scatter(df['heures_etude'],df['moyenne'],c=colors,alpha=0.75,s=60,edgecolors='white',linewidths=0.4)
    ax.set_title("Heures d'étude vs Moyenne",color='white',fontsize=13)
    ax.set_xlabel("Heures d'étude",color='#94a3b8'); ax.set_ylabel('Moyenne',color='#94a3b8'); sp(ax)
    scatter_b64=fig_to_base64(fig)

    fig,ax=mk()
    groupes=[df[df['sexe']==sx]['moyenne'].values for sx in df['sexe'].unique()]
    bp=ax.boxplot(groupes,labels=list(df['sexe'].unique()),patch_artist=True,
                  medianprops=dict(color='#fbbf24',linewidth=2))
    for patch,col in zip(bp['boxes'],['#6366f1','#f472b6','#38bdf8']):
        patch.set_facecolor(col); patch.set_alpha(0.7)
    ax.set_title('Moyenne par sexe',color='white',fontsize=13); sp(ax)
    box_b64=fig_to_base64(fig)

    stats={'n':len(df),'moy_moyenne':round(df['moyenne'].mean(),2),
           'moy_heures':round(df['heures_etude'].mean(),2),
           'moy_depenses':round(df['depenses'].mean(),2),
           'moy_age':round(df['age'].mean(),2)}
    return render_template('dashboard.html',desc=desc,stats=stats,
        hist_b64=hist_b64,scatter_b64=scatter_b64,box_b64=box_b64,erreur=None)

# ─── Régression ────────────────────────────────────────────────────────────────

@app.route('/regression')
@login_required
def regression():
    df=get_dataframe()
    if df is None or len(df)<5:
        return render_template('regression.html',erreur="Données insuffisantes (minimum 5).")
    X=df[['heures_etude']].values; y=df['moyenne'].values
    model=LinearRegression().fit(X,y); y_pred=model.predict(X)
    r2=round(r2_score(y,y_pred),4); mse=round(mean_squared_error(y,y_pred),4)
    a=round(float(model.coef_[0]),4); b=round(float(model.intercept_),4)
    fig,ax=plt.subplots(figsize=(7,4),facecolor='#0f172a'); ax.set_facecolor('#1e293b')
    ax.scatter(X,y,color='#6366f1',s=60,alpha=0.8,edgecolors='white',linewidths=0.4,label='Données')
    xl=np.linspace(X.min(),X.max(),100)
    ax.plot(xl,a*xl+b,color='#f59e0b',linewidth=2.5,label=f'y={a}x+{b}')
    ax.set_title('Régression Linéaire Simple',color='white',fontsize=13)
    ax.set_xlabel("Heures d'étude",color='#94a3b8'); ax.set_ylabel('Moyenne',color='#94a3b8')
    ax.tick_params(colors='#94a3b8'); ax.legend(facecolor='#1e293b',labelcolor='white')
    for s in ax.spines.values(): s.set_edgecolor('#334155')
    reg_b64=fig_to_base64(fig)
    Xm=df[['heures_etude','age','depenses']].values
    modm=LinearRegression().fit(Xm,y); r2m=round(r2_score(y,modm.predict(Xm)),4)
    coefs={col:round(float(c),4) for col,c in zip(['heures_etude','age','depenses'],modm.coef_)}
    coefs['intercept']=round(float(modm.intercept_),4)
    return render_template('regression.html',a=a,b=b,r2=r2,mse=mse,reg_b64=reg_b64,
        r2m=r2m,coefs=coefs,erreur=None)

# ─── PCA ───────────────────────────────────────────────────────────────────────

@app.route('/pca')
@login_required
def pca_view():
    df=get_dataframe()
    if df is None or len(df)<5:
        return render_template('pca.html',erreur="Données insuffisantes (minimum 5).")
    features=['age','heures_etude','moyenne','depenses']
    X_sc=StandardScaler().fit_transform(df[features])
    pca=PCA(); X_pca=pca.fit_transform(X_sc)
    variance=[round(v*100,2) for v in pca.explained_variance_ratio_]
    cumul=[round(sum(variance[:i+1]),2) for i in range(len(variance))]
    comps=[f'PC{i+1}' for i in range(len(variance))]
    fig,ax=plt.subplots(figsize=(6,4),facecolor='#0f172a'); ax.set_facecolor('#1e293b')
    ax.bar(comps,variance,color='#6366f1',alpha=0.8,edgecolor='#818cf8')
    ax.plot(comps,cumul,color='#f59e0b',marker='o',linewidth=2,label='Cumul %')
    ax.set_title('Variance expliquée (PCA)',color='white',fontsize=13)
    ax.set_ylabel('%',color='#94a3b8'); ax.tick_params(colors='#94a3b8')
    ax.legend(facecolor='#1e293b',labelcolor='white')
    for s in ax.spines.values(): s.set_edgecolor('#334155')
    scree_b64=fig_to_base64(fig)
    fig,ax=plt.subplots(figsize=(6,4),facecolor='#0f172a'); ax.set_facecolor('#1e293b')
    colors=['#f472b6' if sx=='F' else '#38bdf8' for sx in df['sexe']]
    ax.scatter(X_pca[:,0],X_pca[:,1],c=colors,alpha=0.8,s=60,edgecolors='white',linewidths=0.4)
    ax.set_xlabel(f'PC1 ({variance[0]}%)',color='#94a3b8')
    ax.set_ylabel(f'PC2 ({variance[1]}%)',color='#94a3b8')
    ax.set_title('Projection PCA (PC1 vs PC2)',color='white',fontsize=13)
    ax.tick_params(colors='#94a3b8')
    for s in ax.spines.values(): s.set_edgecolor('#334155')
    proj_b64=fig_to_base64(fig)
    loadings=pd.DataFrame(pca.components_.T,index=features,columns=comps).round(3).to_dict()
    return render_template('pca.html',variance=variance,cumul=cumul,comps=comps,
        scree_b64=scree_b64,proj_b64=proj_b64,loadings=loadings,erreur=None)

# ─── Classification ────────────────────────────────────────────────────────────

@app.route('/classification')
@login_required
def classification():
    df=get_dataframe()
    if df is None or len(df)<10:
        return render_template('classification.html',erreur="Données insuffisantes (minimum 10).")
    df['niveau']=pd.cut(df['moyenne'],bins=[0,10,12,14,16,18,20.001],
                        labels=['Faible','Passable','Assez Bien','Bien','Tres Bien','Excellent'],right=False)
    df=df.dropna(subset=['niveau'])
    if len(df)<10:
        return render_template('classification.html',erreur="Pas assez de données variées.")
    X=df[['heures_etude','depenses']].values; y=df['niveau'].astype(str).values
    X_tr,X_te,y_tr,y_te=train_test_split(X,y,test_size=0.3,random_state=42)
    knn=KNeighborsClassifier(n_neighbors=min(3,len(X_tr))); knn.fit(X_tr,y_tr)
    acc=round(accuracy_score(y_te,knn.predict(X_te))*100,2) if len(X_te)>0 else None
    ordered=['Faible','Passable','Assez Bien','Bien','Tres Bien','Excellent']
    palette=['#ef4444','#f97316','#eab308','#10b981','#06b6d4','#6366f1']
    counts=pd.Series(y).value_counts(); vals=[counts.get(n,0) for n in ordered]
    fig,ax=plt.subplots(figsize=(7,4),facecolor='#0f172a'); ax.set_facecolor('#1e293b')
    ax.bar(ordered,vals,color=palette,alpha=0.88,edgecolor='white',linewidth=0.5)
    ax.set_title('Distribution des niveaux',color='white',fontsize=13)
    ax.tick_params(colors='#94a3b8'); plt.xticks(rotation=20,ha='right')
    for s in ax.spines.values(): s.set_edgecolor('#334155')
    cls_b64=fig_to_base64(fig)
    return render_template('classification.html',acc=acc,cls_b64=cls_b64,
        n_total=len(df),n_train=len(X_tr),n_test=len(X_te),erreur=None)

# ─── Clustering ────────────────────────────────────────────────────────────────

@app.route('/clustering')
@login_required
def clustering():
    df=get_dataframe()
    if df is None or len(df)<6:
        return render_template('clustering.html',erreur="Données insuffisantes (minimum 6).")
    features=['heures_etude','moyenne','depenses']
    scaler=StandardScaler(); X_sc=scaler.fit_transform(df[features])
    k=min(3,len(df)); kmeans=KMeans(n_clusters=k,random_state=42,n_init=10)
    labels=kmeans.fit_predict(X_sc); df_c=df.copy(); df_c['cluster']=labels
    inertia=[]; ks=range(2,min(8,len(df)+1))
    for ki in ks:
        inertia.append(KMeans(n_clusters=ki,random_state=42,n_init=10).fit(X_sc).inertia_)
    fig,ax=plt.subplots(figsize=(6,4),facecolor='#0f172a'); ax.set_facecolor('#1e293b')
    ax.plot(list(ks),inertia,color='#6366f1',marker='o',linewidth=2.5,markersize=7)
    ax.set_title('Méthode du coude (Elbow)',color='white',fontsize=13)
    ax.set_xlabel('k',color='#94a3b8'); ax.set_ylabel('Inertie',color='#94a3b8')
    ax.tick_params(colors='#94a3b8')
    for s in ax.spines.values(): s.set_edgecolor('#334155')
    elbow_b64=fig_to_base64(fig)
    palette=['#6366f1','#f59e0b','#10b981','#f472b6','#38bdf8']
    fig,ax=plt.subplots(figsize=(6,4),facecolor='#0f172a'); ax.set_facecolor('#1e293b')
    for ci in range(k):
        mask=labels==ci
        ax.scatter(df_c.loc[mask,'heures_etude'],df_c.loc[mask,'moyenne'],
                   color=palette[ci%len(palette)],label=f'Cluster {ci}',
                   alpha=0.8,s=70,edgecolors='white',linewidths=0.4)
    ax.set_title('Clustering K-Means',color='white',fontsize=13)
    ax.set_xlabel("Heures d'étude",color='#94a3b8'); ax.set_ylabel('Moyenne',color='#94a3b8')
    ax.tick_params(colors='#94a3b8'); ax.legend(facecolor='#1e293b',labelcolor='white')
    for s in ax.spines.values(): s.set_edgecolor('#334155')
    clust_b64=fig_to_base64(fig)
    centres=pd.DataFrame(scaler.inverse_transform(kmeans.cluster_centers_),
                         columns=features).round(2).to_dict('records')
    return render_template('clustering.html',k=k,centres=centres,
        elbow_b64=elbow_b64,clust_b64=clust_b64,erreur=None)

# ─── API JSON ──────────────────────────────────────────────────────────────────

@app.route('/api/etudiants')
@login_required
def api_etudiants():
    page=request.args.get('page',1,type=int)
    all_rows=Etudiant.query.order_by(Etudiant.id).all()
    items,total_pages,page=paginate_list(all_rows,page)
    return jsonify({'page':page,'total_pages':total_pages,
                    'total':len(all_rows),'data':[e.to_dict() for e in items]})

if __name__=='__main__':
    app.run(debug=True)
