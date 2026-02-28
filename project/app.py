from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text

app = Flask(__name__)

#MySQL Connection URI
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:Aashu%40123@localhost/club_manager'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

#make routes for home, login, register, and a test route to check database connection
@app.route("/")
def home():
    return render_template("dashboard.html")

@app.route("/profile")
def profile():
    return render_template("profile.html")

@app.route("/login")
def login():
    return render_template("login.html")

@app.route("/register")
def register():
    return render_template("registration.html")

# Database Test Route
@app.route("/test_db")
def test_db():
    try:
        result = db.session.execute(text("SELECT DATABASE();"))
        data = result.fetchone()
        return f"Connected to database: {data}"
    except Exception as e:
        return str(e)


@app.route("/debug")
def debug():
    result = db.session.execute(text("SELECT @@port, @@hostname, DATABASE();"))
    return str(result.fetchone())


@app.route("/add_club")
def add_club():
    db.session.execute(text("""
        INSERT INTO clubs (name, description, image_path)
        VALUES ('Test Club', 'Test Description', 'test.png')
    """))
    db.session.commit()

    result = db.session.execute(text("SELECT * FROM clubs"))
    rows = result.fetchall()

    return str(rows)


if __name__ == "__main__":
    app.run(debug=True)