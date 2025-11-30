import sqlite3
from flask import Flask, jsonify, render_template, request
import os
# ... (Fonctions ensure_database, init_tables, query_db restent inchangées) ...

app = Flask(__name__)

DB_FILE = 'butsd.sqlite'
INIT_SQL_FILE = 'init_db.sql'

def ensure_database():
    if not os.path.exists(DB_FILE):
        print(f"🛠️ Création de la base '{DB_FILE}'...")
        open(DB_FILE, 'w').close()
    else:
        print(f"ℹ️ Base '{DB_FILE}' déjà existante.")

def init_tables():
    ensure_database()
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    with open(INIT_SQL_FILE, 'r', encoding='utf-8') as f:
        sql = f.read()
    for stmt in sql.split(';'):
        stmt = stmt.strip()
        if stmt:
            try:
                cur.execute(stmt)
            except Exception as e:
                if "no such table" not in str(e) and "uniqueness" not in str(e):
                    print(f"⚠️ Erreur SQL : {e}\n→ {stmt}")
    conn.commit()
    conn.close()
    print("✅ Tables initialisées")

def query_db(query, args=()):
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(query, args)
    rows = cur.fetchall()
    conn.close()
    return [dict(row) for row in rows]

# =================================================================
# API POUR LES GRAPHIQUES ET FILTRES
# =================================================================

@app.route("/api/heures")
def api_heures():
    # Heures totales, non filtrées, pour le Doughnut principal
    query = """
        SELECT c.id_competence, c.intitule, SUM(a.heure) AS total_heures
        FROM COMPETENCE c
        LEFT JOIN ACTIVITE_PEDAGOGIQUE a ON a.id_competence = c.id_competence
        GROUP BY c.id_competence, c.intitule
        ORDER BY c.id_competence;
    """
    return jsonify(query_db(query))

@app.route("/api/heures_filtrees")
def api_heures_filtrees():
    """
    Récupère la répartition des heures pour un semestre ou une année spécifiée.
    Paramètres: periode=S1 ou periode=BUT1
    """
    periode = request.args.get('periode')
    args = []
    where_clause = ""
    
    if periode and periode.startswith('S'):
        # Filtrage par Semestre (ex: S1, S2, ...)
        semestre = int(periode[1:])
        where_clause = "WHERE a.semestre = ?"
        args.append(semestre)
    elif periode and periode.startswith('BUT'):
        # Filtrage par Année (ex: BUT1, BUT2, BUT3)
        # Supposons BUT1 = S1+S2, BUT2 = S3+S4, BUT3 = S5+S6
        annee_num = int(periode[3:])
        semestres = []
        if annee_num == 1: semestres = [1, 2]
        elif annee_num == 2: semestres = [3, 4]
        elif annee_num == 3: semestres = [5, 6]
        
        if semestres:
            placeholders = ', '.join('?' for _ in semestres)
            where_clause = f"WHERE a.semestre IN ({placeholders})"
            args.extend(semestres)
        else:
             return jsonify({"error": "Période BUT non reconnue"}), 400

    query = f"""
        SELECT c.id_competence, SUM(a.heure) AS heures_periode
        FROM COMPETENCE c
        LEFT JOIN ACTIVITE_PEDAGOGIQUE a ON a.id_competence = c.id_competence
        {where_clause}
        GROUP BY c.id_competence
        ORDER BY c.id_competence;
    """
    return jsonify(query_db(query, args))

# ... (Les routes api_competences, api_test, api_acs_par_competence restent inchangées) ...
@app.route("/api/competences")
def api_competences():
    query = "SELECT id_competence, intitule, description FROM COMPETENCE ORDER BY id_competence"
    return jsonify(query_db(query))

@app.route("/api/test")
def api_test(): 
    query = """
        SELECT c.intitule AS competence, a.semestre, AVG(a.heure) AS moyenne_heures
        FROM ACTIVITE_PEDAGOGIQUE a
        JOIN COMPETENCE c ON a.id_competence = c.id_competence
        GROUP BY c.intitule, a.semestre
        ORDER BY a.semestre, c.id_competence;
    """
    return jsonify(query_db(query))

@app.route("/api/competence/<string:id_competence>/acs")
def api_acs_par_competence(id_competence):
    query = """
        SELECT
            ac.id_ac,
            ac.intitule,
            ac.preuve
        FROM CORRESPONDANCE cor
        JOIN APPRENTISSAGE_CRITIQUE ac ON cor.id_ac = ac.id_ac
        WHERE cor.id_competence = ?
        ORDER BY ac.id_ac;
    """
    return jsonify(query_db(query, (id_competence,)))

# =================================================================
# NOUVELLE ROUTE POUR LES PROJETS (Utilisation de données fictives)
# =================================================================

@app.route("/api/projets")
def api_projets():
    # Générez des données fictives pour les projets personnels
    projets = [
        {
            "nom": "Analyse de Sentiments et Visualisation (IA)",
            "description": "Collecte de données textuelles et application d'un modèle d'apprentissage supervisé pour classer les opinions. Création d'un dashboard interactif.",
            "competences": ["C2", "C3", "C4"],
            "outils": ["Python", "NLTK", "Scikit-learn", "Streamlit"],
            "duree_h": 85,
            "github_url": "#",
            "rapport_url": "#"
        },
        {
            "nom": "Pipeline ETL et Data Warehouse",
            "description": "Conception et implémentation d'un entrepôt de données pour l'analyse des ventes. Scripting d'intégration (ETL) et modélisation en étoile.",
            "competences": ["C1", "C4"],
            "outils": ["SQL", "Pandas", "Airflow", "PostgreSQL"],
            "duree_h": 120,
            "github_url": "#",
            "rapport_url": "#"
        },
        {
            "nom": "Modélisation Financière et Prédictions",
            "description": "Analyse des séries temporelles de données boursières, application de modèles ARIMA et présentation des résultats à un public non-technique.",
            "competences": ["C2", "C3"],
            "outils": ["R", "Shiny", "Prophet"],
            "duree_h": 70,
            "github_url": "#",
            "rapport_url": "#"
        }
    ]
    return jsonify(projets)


# =================================================================
# ROUTE PRINCIPALE
# =================================================================

@app.route("/")
def index():
    return render_template("index.html")

if __name__ == "__main__":
    # Assurez-vous d'avoir lancé init_db.sql au moins une fois
    init_tables() 
    app.run(debug=True, port=5000)