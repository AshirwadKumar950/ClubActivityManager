from flask import Flask, redirect, render_template, url_for, request, session, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text
from functools import wraps
from datetime import datetime
import random
import string
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
#Secret key required for session
app.secret_key = "super_secret_key_change_this"

# MySQL Connection URI
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:Aashu%40123@localhost/club_manager'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

#  -------------------- MODEL --------------------
class Club(db.Model):
    __tablename__ = 'clubs'

    club_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=False)
    image_path = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())

    # Relationships
    students = db.relationship('Student', backref='club', lazy=True)
    activities = db.relationship('Activity', backref='club', lazy=True)


class Student(db.Model):
    __tablename__ = 'students'

    student_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    club_id = db.Column(db.Integer, db.ForeignKey('clubs.club_id', ondelete="SET NULL"))
    completed_activities = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())

    # Relationship
    participations = db.relationship('ActivityParticipant', backref='student', lazy=True)
    

class Activity(db.Model):
    __tablename__ = 'activities'

    activity_id = db.Column(db.Integer, primary_key=True)
    club_id = db.Column(db.Integer, db.ForeignKey('clubs.club_id', ondelete="CASCADE"), nullable=False)
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    status = db.Column(
        db.Enum('upcoming', 'ongoing', 'finished'),
        default='upcoming'
    )
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())

    # Relationship
    participants = db.relationship('ActivityParticipant', backref='activity', lazy=True)
    
    
class ActivityParticipant(db.Model):
    __tablename__ = 'activity_participants'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.student_id', ondelete="CASCADE"), nullable=False)
    activity_id = db.Column(db.Integer, db.ForeignKey('activities.activity_id', ondelete="CASCADE"), nullable=False)
    completed = db.Column(db.Boolean, default=False)
    registered_at = db.Column(db.DateTime, default=db.func.current_timestamp())

    __table_args__ = (
        db.UniqueConstraint('student_id', 'activity_id'),
    )
# -------------------- CREATE TABLE --------------------
with app.app_context():
    db.create_all()


# -------------------- CAPTCHA GENERATOR --------------------
def generate_captcha(length=5):
    characters = string.ascii_uppercase + string.digits
    captcha = ''.join(random.choice(characters) for _ in range(length))
    return captcha


# -------------------- LOGIN REQUIRED DECORATOR --------------------
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get("role") != "admin":
            flash("Unauthorized access!")
            return redirect(url_for("dashboard"))
        return f(*args, **kwargs)
    return decorated_function

# -------------------- REGISTER ROUTE --------------------
@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':
        student_id = int(request.form['student_id'])
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form['confirm_password']

        if password != confirm_password:
            flash("Passwords do not match!")
            return redirect(url_for('register'))

        existing_student = Student.query.filter_by(student_id=student_id).first()
        if existing_student:
            flash("Student ID already registered!")
            return redirect(url_for('register'))

        existing_email = Student.query.filter_by(email=email).first()
        if existing_email:
            flash("Email already registered!")
            return redirect(url_for('register'))

        hashed_password = generate_password_hash(password)

        new_student = Student(
            student_id=student_id,
            name=name,
            email=email,
            password_hash=hashed_password
        )

        db.session.add(new_student)
        db.session.commit()

        flash("Registration Successful! Please login.")
        return redirect(url_for('login'))

    return render_template('register.html')


# -------------------- LOGIN ROUTE --------------------
@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':
        student_id = int(request.form['studentId'])
        password = request.form['password']
        user_captcha = request.form['captcha_input']
        session_captcha = session.get('captcha')

        # 1️⃣ Check captcha
        if user_captcha != session_captcha:
            flash("Invalid Captcha!")
            return redirect(url_for('login'))

        # 2️⃣ Verify student
        student = Student.query.filter_by(student_id=student_id).first()

        # 🔐 Secure password check
        if student and check_password_hash(student.password_hash, password):
            session['user'] = student.student_id
            session['role'] = 'student'
            session.pop('captcha', None)
            flash("Login Successful!")
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid Student ID or Password")
            return redirect(url_for('login'))

    # GET request → generate captcha
    captcha = generate_captcha()
    session['captcha'] = captcha

    return render_template('login.html', captcha=captcha)

#admin login route where admin can login with the credentials 
#and access the admin dashboard to manage clubs, students, 
#activities and update score of the students
@app.route("/admin_login", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        if username == "admin" and password == "admin123":
            session["user"] = "admin"
            session["role"] = "admin"
            flash("Admin login successful!")
            return redirect(url_for("admin"))

        flash("Invalid admin credentials")
        return redirect(url_for("admin_login"))

    # If GET request
    return render_template("admin_login.html")

@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("home"))


#Routes

#this is home page route where admin and student option are given
@app.route("/")
def home():
    return render_template("home.html")


#dashboard route where all clubs will be shown and student can click 
#on the club to see the details of the club and activities of the club
@app.route("/dashboard")
@login_required
def dashboard():
    clubs = Club.query.all()
    return render_template("dashboard.html", clubs=clubs)


#admin route where admin can manage clubs, students, activities and update score of the students
@app.route("/admin")
@admin_required
def admin():
    return render_template("admin.html")


#profile route where student can see their profile and score
@app.route("/profile")
@login_required
def profile():
    return render_template("profile.html")


#admin management routes where admin can manage clubs, students, activities and verify students
@app.route("/manage_clubs")
@admin_required
def manage_clubs():
    return render_template("manage_clubs.html")


@app.route("/manage_students")
@admin_required
def manage_students():
    return render_template("manage_students.html")


@app.route("/manage_activities")
@admin_required
def manage_activities():
    return render_template("manage_activities.html")


@app.route("/verification_students")
@admin_required
def verification_students():
    return render_template("verification_students.html")


#add clubs in the database and show all clubs in the database
@app.route("/add_club", methods=["POST"])
@admin_required
def add_club():
    name = request.form["name"]
    description = request.form["description"]
    image_path = request.form["image_path"]

    db.session.execute(text("""
        INSERT INTO clubs (name, description, image_path)
        VALUES (:name, :description, :image_path)
    """), {
        "name": name,
        "description": description,
        "image_path": image_path
    })

    db.session.commit()
    return redirect(url_for("manage_clubs"))


#
@app.route("/update_score", methods=["POST"])
@admin_required
def update_score():
    student_id = int(request.form["student_id"])
    score_to_add = int(request.form["score"])

    db.session.execute(text("""
        UPDATE students 
        SET completed_activities = completed_activities + :score 
        WHERE student_id = :student_id
    """), {"score": score_to_add, "student_id": student_id})

    db.session.commit()

    return redirect(url_for("admin"))


@app.route("/club/<club_name>")
@login_required
def club_page(club_name):

    # Fetch club by name
    club = db.session.execute(text("""
        SELECT * FROM clubs WHERE name = :name
    """), {"name": club_name}).mappings().first()

    if not club:
        return "Club not found"

    # Fetch activities of that club
    activities = db.session.execute(text("""
        SELECT *,
        CASE
            WHEN start_time > NOW() THEN 'upcoming'
            WHEN start_time <= NOW() AND end_time >= NOW() THEN 'ongoing'
            ELSE 'finished'
        END AS computed_status
        FROM activities
        WHERE club_id = :club_id
        ORDER BY start_time DESC
    """), {"club_id": club["club_id"]}).mappings().all()

    return render_template(
        "club_page.html",
        club=club,
        activities=activities
    )
    
if __name__ == "__main__":
    app.run(debug=True)
