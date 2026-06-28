import mysql.connector
import pandas as pd
import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
from io import BytesIO
import base64

from reportlab.pdfgen import canvas
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet

from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    redirect,
    send_file,
    session
)

from model import RecommendationEngine

# -----------------------------------------
# Flask App
# -----------------------------------------

app = Flask(__name__)

app.secret_key = "assessment_secret_key"

# -----------------------------------------
# MySQL Connection
# -----------------------------------------

conn = mysql.connector.connect(
    host="reseau.proxy.rlwy.net",
    port=23304,
    user="root",
    password="UmbuUHFEnqmeaTzDBGfuIadtSUuSLAjne",
    database="railway"
)

cursor = conn.cursor()

# -----------------------------------------
# Recommendation Model
# -----------------------------------------

engine = RecommendationEngine(
    "data/assessments.csv"
)

# -----------------------------------------
# Home
# -----------------------------------------

@app.route("/")
def home():

    if "username" not in session:
        return redirect("/login")

    return render_template(
        "index.html"
    )

# -----------------------------------------
# Login
# -----------------------------------------
@app.route("/register", methods=["GET","POST"])
def register():

    if request.method == "POST":

        fullname = request.form["fullname"]
        email = request.form["email"]
        username = request.form["username"]
        password = request.form["password"]

        cursor.execute(
            "SELECT * FROM users WHERE username=%s OR email=%s",
            (username,email)
        )

        user = cursor.fetchone()

        if user:
            return render_template(
                "register.html",
                error="User already exists."
            )

        cursor.execute(
            """
            INSERT INTO users(fullname,email,username,password)
            VALUES(%s,%s,%s,%s)
            """,
            (fullname,email,username,password)
        )

        conn.commit()

        return redirect("/login")

    return render_template("register.html")
@app.route("/login", methods=["GET","POST"])
def login():

    if request.method=="POST":

        username=request.form["username"]
        password=request.form["password"]

        cursor.execute(
            "SELECT * FROM users WHERE username=%s AND password=%s",
            (username,password)
        )

        user=cursor.fetchone()

        if user:

            session["username"]=username

            return redirect("/")

        return render_template(
            "login.html",
            error="Invalid Username or Password"
        )

    return render_template("login.html")
# -----------------------------------------
# Logout
# -----------------------------------------

@app.route("/logout")
def logout():

    session.clear()

    return redirect("/login")

# -----------------------------------------
# Recommendation
# -----------------------------------------

@app.route("/recommend", methods=["POST"])
def recommend():

    data = request.get_json()

    query = data.get("query")

    cursor.execute(
        """
        INSERT INTO search_history(query)
        VALUES(%s)
        """,
        (query,)
    )

    conn.commit()

    results = engine.recommend(query)

    if results.empty:

        return jsonify([
            {
                "assessment_name": "No Match Found",
                "level": "-",
                "description": "No assessment available.",
                "match_score": 0
            }
        ])

    return jsonify(
        results.to_dict(
            orient="records"
        )
    )

# -----------------------------------------
# Search History
# -----------------------------------------

@app.route("/history")
def history():

    cursor.execute(
        """
        SELECT id,
               query,
               search_time
        FROM search_history
        ORDER BY id DESC
        """
    )

    history_data = cursor.fetchall()

    return render_template(
        "history.html",
        history=history_data
    )

# -----------------------------------------
# Delete Search
# -----------------------------------------

@app.route("/delete/<int:id>")
def delete_history(id):

    cursor.execute(
        """
        DELETE FROM search_history
        WHERE id=%s
        """,
        (id,)
    )

    conn.commit()

    return redirect("/history")

# -----------------------------------------
# Clear History
# -----------------------------------------

@app.route("/clear_history")
def clear_history():

    cursor.execute(
        """
        DELETE FROM search_history
        """
    )

    conn.commit()

    return redirect("/history")
# -----------------------------------------
# Dashboard
# -----------------------------------------

@app.route("/dashboard")
def dashboard():

    cursor.execute("""
        SELECT query, COUNT(*) AS total
        FROM search_history
        GROUP BY query
        ORDER BY total DESC
        LIMIT 5
    """)

    data = cursor.fetchall()

    labels = [row[0] for row in data]
    values = [row[1] for row in data]

    # -------------------------------
    # Bar Chart
    # -------------------------------

    plt.figure(figsize=(7,4))

    plt.bar(
        labels,
        values,
        color="royalblue"
    )

    plt.title("Top Searches")
    plt.xlabel("Skills")
    plt.ylabel("Search Count")

    img = BytesIO()

    plt.savefig(
        img,
        format="png",
        bbox_inches="tight"
    )

    img.seek(0)

    graph_url = base64.b64encode(
        img.getvalue()
    ).decode()

    plt.close()

    # -------------------------------
    # Pie Chart
    # -------------------------------

    plt.figure(figsize=(5,5))

    plt.pie(
        values,
        labels=labels,
        autopct="%1.1f%%",
        startangle=90
    )

    plt.title("Search Distribution")

    img2 = BytesIO()

    plt.savefig(
        img2,
        format="png",
        bbox_inches="tight"
    )

    img2.seek(0)

    pie_chart = base64.b64encode(
        img2.getvalue()
    ).decode()

    plt.close()

    # -------------------------------
    # Total Searches
    # -------------------------------

    cursor.execute(
        "SELECT COUNT(*) FROM search_history"
    )

    total_searches = cursor.fetchone()[0]

    # -------------------------------
    # Latest Search
    # -------------------------------

    cursor.execute("""
        SELECT query
        FROM search_history
        ORDER BY id DESC
        LIMIT 1
    """)

    latest = cursor.fetchone()

    if latest:
        latest_search = latest[0]
    else:
        latest_search = "N/A"

    # -------------------------------
    # Most Searched
    # -------------------------------

    cursor.execute("""
        SELECT query,
               COUNT(*) AS total
        FROM search_history
        GROUP BY query
        ORDER BY total DESC
        LIMIT 1
    """)

    most = cursor.fetchone()

    if most:
        most_searched = most[0]
    else:
        most_searched = "N/A"

    return render_template(

        "dashboard.html",

        graph_url=graph_url,

        pie_chart=pie_chart,

        total_searches=total_searches,

        latest_search=latest_search,

        most_searched=most_searched
    )


# -----------------------------------------
# Download PDF
# -----------------------------------------

@app.route("/download_pdf")
def download_pdf():

    cursor.execute(
        """
        SELECT query,
               search_time
        FROM search_history
        ORDER BY id DESC
        """
    )

    rows = cursor.fetchall()

    pdf = SimpleDocTemplate("report.pdf")

    styles = getSampleStyleSheet()

    elements = []

    elements.append(

        Paragraph(

            "Assessment Recommendation Engine Report",

            styles["Title"]

        )

    )

    elements.append(Spacer(1,20))

    table_data = [["Query","Time"]]

    for row in rows:

        table_data.append([
            str(row[0]),
            str(row[1])
        ])

    table = Table(table_data)

    table.setStyle(

        TableStyle([

            ("BACKGROUND",(0,0),(-1,0),colors.darkblue),

            ("TEXTCOLOR",(0,0),(-1,0),colors.white),

            ("GRID",(0,0),(-1,-1),1,colors.black),

            ("BACKGROUND",(0,1),(-1,-1),colors.beige)

        ])

    )

    elements.append(table)

    pdf.build(elements)

    return send_file(

        "report.pdf",

        as_attachment=True

    )


# -----------------------------------------
# Download CSV
# -----------------------------------------

@app.route("/download_csv")
def download_csv():

    cursor.execute("""

        SELECT query,

               search_time

        FROM search_history

    """)

    rows = cursor.fetchall()

    df = pd.DataFrame(

        rows,

        columns=[

            "Query",

            "Search Time"

        ]

    )

    df.to_csv(

        "history.csv",

        index=False

    )

    return send_file(

        "history.csv",

        as_attachment=True

    )
# -----------------------------------------
# Mock Test
# -----------------------------------------

@app.route("/test")
def test():

    return render_template(
        "test.html"
    )


# -----------------------------------------
# Result
# -----------------------------------------

@app.route("/result", methods=["POST"])
def result():

    score = 0

    answers = {

        "q1": "Python",
        "q2": "MySQL",
        "q3": "Framework",
        "q4": "Frontend",
        "q5": "Styling"

    }

    for question, answer in answers.items():

        if request.form.get(question) == answer:

            score += 1

    total_questions = len(answers)

    percentage = round(
        (score / total_questions) * 100,
        2
    )

    if percentage >= 80:

        grade = "A"

        status = "Excellent"

    elif percentage >= 60:

        grade = "B"

        status = "Good"

    elif percentage >= 40:

        grade = "C"

        status = "Average"

    else:

        grade = "F"

        status = "Needs Improvement"

    return render_template(

        "result.html",

        score=score,

        total=total_questions,

        percentage=percentage,

        grade=grade,

        status=status

    )


# -----------------------------------------
# Certificate
# -----------------------------------------

@app.route("/certificate")
def certificate():

    pdf = canvas.Canvas(
        "certificate.pdf"
    )

    pdf.setTitle(
        "Certificate"
    )

    pdf.setFont(
        "Helvetica-Bold",
        28
    )

    pdf.drawCentredString(
        300,
        760,
        "CERTIFICATE OF COMPLETION"
    )

    pdf.setFont(
        "Helvetica",
        18
    )

    pdf.drawCentredString(
        300,
        700,
        "Assessment Recommendation Engine"
    )

    pdf.drawCentredString(
        300,
        660,
        "This Certificate is awarded to"
    )
    fullname = session.get(
    "fullname",
    "Participant"
)
    pdf.setFont(
        "Helvetica-Bold",
        24
    )
    pdf.drawCentredString(
        300,
        620,
        fullname
    )

    pdf.setFont(
        "Helvetica",
        18
    )

    pdf.drawCentredString(
        300,
        570,
        "For Successfully Completing"
    )

    pdf.drawCentredString(
        300,
        540,
        "Online Mock Assessment"
    )

    pdf.drawCentredString(
        300,
        470,
        "Best Wishes!"
    )

    pdf.save()

    return send_file(

        "certificate.pdf",

        as_attachment=True

    )


# -----------------------------------------
# About
# -----------------------------------------

@app.route("/about")
def about():

    return """

    <center>

    <h1>

    Assessment Recommendation Engine

    </h1>

    <h3>

    Developed using

    Flask, Python, MySQL,

    Scikit-Learn,

    Pandas,

    Bootstrap,

    Matplotlib

    </h3>

    </center>

    """


# -----------------------------------------
# Contact
# -----------------------------------------

@app.route("/contact")
def contact():

    return """

    <center>

    <h2>

    Contact

    </h2>

    <p>

    Email :

    admin@example.com

    </p>

    </center>

    """


# -----------------------------------------
# Run Application
# -----------------------------------------
@app.route("/admin")
def admin():

    if "username" not in session:
        return redirect("/login")

    cursor.execute("SELECT COUNT(*) FROM users")
    total_users = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM search_history")
    total_searches = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM assessments")
    total_assessments = cursor.fetchone()[0]

    cursor.execute("""
    SELECT query,COUNT(*) total
    FROM search_history
    GROUP BY query
    ORDER BY total DESC
    LIMIT 1
    """)

    top = cursor.fetchone()

    if top:
        top_skill = top[0]
    else:
        top_skill = "No Data"

    cursor.execute("""
    SELECT level,COUNT(*)
    FROM assessments
    GROUP BY level
    """)

    level_data = cursor.fetchall()

    beginner = 0
    intermediate = 0
    advanced = 0

    for row in level_data:

        if row[0] == "Beginner":
            beginner = row[1]

        elif row[0] == "Intermediate":
            intermediate = row[1]

        elif row[0] == "Advanced":
            advanced = row[1]

    cursor.execute("""
    SELECT username
    FROM users
    ORDER BY id DESC
    LIMIT 5
    """)

    latest_users = cursor.fetchall()

    return render_template(
        "admin.html",
        total_users=total_users,
        total_searches=total_searches,
        total_assessments=total_assessments,
        top_skill=top_skill,
        beginner=beginner,
        intermediate=intermediate,
        advanced=advanced,
        latest_users=latest_users
    )
@app.route("/search_assessment", methods=["GET"])
def search_assessment():

    keyword = request.args.get("keyword")

    cursor.execute("""
        SELECT *
        FROM assessments
        WHERE assessment_name LIKE %s
    """, ("%" + keyword + "%",))

    assessments = cursor.fetchall()

    return render_template(
        "admin.html",
        assessments=assessments
    )
@app.route("/add_assessment", methods=["GET","POST"])
def add_assessment():

    if request.method=="POST":

        name=request.form["name"]
        level=request.form["level"]
        description=request.form["description"]

        cursor.execute("""

        INSERT INTO assessments

        (assessment_name,level,description)

        VALUES(%s,%s,%s)

        """,(name,level,description))

        conn.commit()

        return redirect("/admin")

    return render_template("add_assessment.html")
@app.route("/delete_assessment/<int:id>")
def delete_assessment(id):

    cursor.execute(
        "DELETE FROM assessments WHERE id=%s",
        (id,)
    )

    conn.commit()

    return redirect("/admin")
@app.route("/edit/<int:id>", methods=["GET","POST"])
def edit(id):

    if request.method=="POST":

        name=request.form["name"]
        level=request.form["level"]
        description=request.form["description"]

        cursor.execute("""

        UPDATE assessments

        SET

        assessment_name=%s,

        level=%s,

        description=%s

        WHERE id=%s

        """,(name,level,description,id))

        conn.commit()

        return redirect("/admin")

    cursor.execute(

    "SELECT * FROM assessments WHERE id=%s",

    (id,)

    )

    assessment=cursor.fetchone()

    return render_template(

    "edit.html",

    assessment=assessment

    )
@app.route("/users")
def users():

    cursor.execute("SELECT * FROM users")

    users=cursor.fetchall()

    return render_template(

    "users.html",

    users=users

    )
@app.route("/filter_assessment")
def filter_assessment():

    level = request.args.get("level")

    cursor.execute("""
        SELECT *
        FROM assessments
        WHERE level=%s
    """,(level,))

    assessments = cursor.fetchall()

    return render_template(
        "admin.html",
        assessments=assessments
    )
if __name__ == "__main__":

    app.run(

        debug=True

    )