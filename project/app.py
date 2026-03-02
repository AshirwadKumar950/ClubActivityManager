from flask import Flask, redirect, render_template, url_for, request, session, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text
from functools import wraps
from datetime import datetime
import random
import string
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "super_secret_key"
#MySQL Connection URI
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:Aashu%40123@localhost/club_manager'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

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
    password = db.Column(db.String(255), nullable=False)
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

with app.app_context():
    db.create_all()


app.secret_key = "something_random"

#render the home 
@app.route('/')
def home():
    return render_template("home.html")


# ---------------- ADMIN LOGIN ----------------
@app.route('/admin_login', methods=['GET', 'POST'])
def admin_login():

    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        if username == "Aashu" and password == "Aashu@123":
            return redirect(url_for('admin'))   # Redirect to admin page
        else:
            flash("Invalid Admin Credentials!")
            return redirect(url_for('admin_login'))

    # If GET request → show login page
    return render_template("admin_login.html")


# ---------------- ADMIN DASHBOARD ----------------
@app.route('/admin')
def admin():
    return render_template("admin.html")

# ---------------- MANAGE CLUBS ----------------
@app.route('/manage_clubs', methods=['GET', 'POST'])
def manage_clubs():

    if request.method == 'POST':
        action = request.form.get('action')

        # ADD CLUB
        if action == "add":
            name = request.form.get('name')
            description = request.form.get('description')
            image_path = request.form.get('image_path')

            # Check if club already exists
            existing = Club.query.filter_by(name=name).first()
            if existing:
                flash("Club already exists!")
                return redirect(url_for('manage_clubs'))

            new_club = Club(
                name=name,
                description=description,
                image_path=image_path
            )

            db.session.add(new_club)
            db.session.commit()

            flash("Club added successfully!")
            return redirect(url_for('manage_clubs'))

        # REMOVE CLUB
        elif action == "remove":
            name = request.form.get('remove_name')

            club = Club.query.filter_by(name=name).first()
            if not club:
                flash("Club not found!")
                return redirect(url_for('manage_clubs'))

            db.session.delete(club)
            db.session.commit()

            flash("Club removed successfully!")
            return redirect(url_for('manage_clubs'))

    clubs = Club.query.all()
    return render_template("manage_clubs.html", clubs=clubs)

# ---------------- MANAGE STUDENTS ----------------
@app.route('/manage_students', methods=['GET', 'POST'])
def manage_students():

    if request.method == 'POST':
        email = request.form.get('remove_email')

        student = Student.query.filter_by(email=email).first()

        if not student:
            flash("Student not found!")
            return redirect(url_for('manage_students'))

        db.session.delete(student)
        db.session.commit()

        flash("Student removed successfully!")
        return redirect(url_for('manage_students'))

    students = Student.query.all()
    return render_template("manage_students.html", students=students)


# ---------------- MANAGE ACTIVITIES ----------------
@app.route('/manage_activities', methods=['GET', 'POST'])
def manage_activities():

    # 🔥 AUTO DELETE EXPIRED ACTIVITIES
    now = datetime.now()
    expired_activities = Activity.query.filter(Activity.end_time < now).all()

    for activity in expired_activities:

        # Get all participants of this activity
        participants = ActivityParticipant.query.filter_by(
            activity_id=activity.activity_id
        ).all()

        for participant in participants:

            if participant.completed:
                student = Student.query.get(participant.student_id)
                if student:
                    student.completed_activities += 1

            db.session.delete(participant)

        db.session.delete(activity)

    db.session.commit()


    if request.method == 'POST':
        action = request.form.get('action')

        # -------- ADD ACTIVITY --------
        if action == "add":
            club_id = request.form.get('club_id')
            name = request.form.get('name')
            description = request.form.get('description')
            start_time = request.form.get('start_time')
            end_time = request.form.get('end_time')

            new_activity = Activity(
                club_id=club_id,
                name=name,
                description=description,
                start_time=datetime.strptime(start_time, "%Y-%m-%dT%H:%M"),
                end_time=datetime.strptime(end_time, "%Y-%m-%dT%H:%M"),
                status="upcoming"
            )

            db.session.add(new_activity)
            db.session.commit()

            flash("Activity added successfully!")
            return redirect(url_for('manage_activities'))

        # -------- REMOVE ACTIVITY --------
        elif action == "remove":
            activity_id = request.form.get('activity_id')

            activity = Activity.query.get(activity_id)

            if not activity:
                flash("Activity not found!")
                return redirect(url_for('manage_activities'))

            db.session.delete(activity)
            db.session.commit()

            flash("Activity removed successfully!")
            return redirect(url_for('manage_activities'))

    clubs = Club.query.all()
    activities = Activity.query.all()

    return render_template(
        "manage_activities.html",
        clubs=clubs,
        activities=activities
    )


#fetch all rows from the club table
@app.route('/dashboard')
def dashboard():
    clubs = Club.query.all()   # Fetch from database
    return render_template("dashboard.html", clubs=clubs)


# ---------------- REGISTER ----------------
@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':
        student_id = request.form.get('student_id')
        name = request.form.get('full_name')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')

        # 🔹 Check if passwords match
        if password != confirm_password:
            flash("Passwords do not match!")
            return redirect(url_for('register'))

        # 🔹 Check if email already exists
        existing_user = Student.query.filter_by(email=email).first()
        if existing_user:
            flash("Email already registered!")
            return redirect(url_for('register'))

        # 🔹 Hash the password
        hashed_password = generate_password_hash(password)

        # 🔹 Create new student
        new_student = Student(
            student_id=student_id,
            name=name,
            email=email,
            password=hashed_password
        )

        db.session.add(new_student)
        db.session.commit()

        flash("Registration successful! Please login.")
        return redirect(url_for('student_login'))

    return render_template("register.html")


# -------------------- CAPTCHA GENERATOR --------------------
def generate_captcha(length=5):
    characters = string.ascii_uppercase + string.digits
    captcha = ''.join(random.choice(characters) for _ in range(length))
    return captcha

# ---------------- STUDENT LOGIN ----------------
@app.route('/student_login', methods=['GET', 'POST'])
def student_login():

    if request.method == 'POST':

        email = request.form.get('email')
        password = request.form.get('password')
        user_captcha = request.form.get('captcha_input')
        session_captcha = session.get('captcha')

        # 1️⃣ Check captcha
        if user_captcha != session_captcha:
            flash("Invalid Captcha!")
            return redirect(url_for('student_login'))

        # 2️⃣ Check if student exists
        student = Student.query.filter_by(email=email).first()

        if not student:
            flash("No account found with this email!")
            return redirect(url_for('student_login'))

        # 3️⃣ Verify password
        if not check_password_hash(student.password, password):
            flash("Incorrect password!")
            return redirect(url_for('student_login'))

        # 4️⃣ Store session
        session['user'] = student.student_id
        session['user_name'] = student.name
        session['role'] = 'student'

        # Remove captcha after success
        session.pop('captcha', None)

        flash("Login successful!")
        return redirect(url_for('dashboard'))

    # Generate captcha for GET request
    captcha = generate_captcha()
    session['captcha'] = captcha

    return render_template("student_login.html", captcha=captcha)

@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.")
    return redirect(url_for("home"))

def student_login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            return redirect(url_for('student_login'))
        return f(*args, **kwargs)
    return decorated_function


@app.route("/club/<club_name>")
@student_login_required
def club_page(club_name):

    # Get logged in student
    student = Student.query.get(session['user'])

    # Get club
    club = Club.query.filter_by(name=club_name).first()
    if not club:
        return "Club not found"

    # Update finished activities (score increment logic)
    finished_activities = Activity.query.filter(
        Activity.end_time < datetime.now()
    ).all()

    for activity in finished_activities:
        participants = ActivityParticipant.query.filter_by(
            activity_id=activity.activity_id,
            completed=False
        ).all()

        for p in participants:
            stud = Student.query.get(p.student_id)
            stud.completed_activities += 1
            p.completed = True

    db.session.commit()

    # Fetch activities for this club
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
    """), {"club_id": club.club_id}).mappings().all()

    # Get student participation ids
    participated_ids = {
        p.activity_id for p in student.participations
    }

    return render_template(
        "club_page.html",
        club=club,
        activities=activities,
        student=student,
        participated_ids=participated_ids
    )

@app.route("/join_club/<int:club_id>")
@student_login_required
def join_club(club_id):

    student = Student.query.get(session['user'])

    if student.club_id == club_id:
        flash("Already joined this club.")
        return redirect(request.referrer)

    student.club_id = club_id
    db.session.commit()

    flash("Successfully joined club!")
    return redirect(request.referrer)


@app.route("/participate/<int:activity_id>")
@student_login_required
def participate(activity_id):

    student = Student.query.get(session['user'])
    activity = Activity.query.get(activity_id)

    if not activity:
        return redirect(request.referrer)

    # Must join club first
    if student.club_id != activity.club_id:
        flash("Join the club first!")
        return redirect(request.referrer)

    # Cannot join finished
    if activity.end_time < datetime.now():
        flash("Activity already finished.")
        return redirect(request.referrer)

    existing = ActivityParticipant.query.filter_by(
        student_id=student.student_id,
        activity_id=activity_id
    ).first()

    if existing:
        flash("Already participating.")
        return redirect(request.referrer)

    new_participation = ActivityParticipant(
        student_id=student.student_id,
        activity_id=activity_id
    )

    db.session.add(new_participation)
    db.session.commit()

    flash("Participation successful!")
    return redirect(request.referrer)


@app.route("/withdraw/<int:activity_id>")
@student_login_required
def withdraw(activity_id):

    participation = ActivityParticipant.query.filter_by(
        student_id=session['user'],
        activity_id=activity_id
    ).first()

    if participation:
        db.session.delete(participation)
        db.session.commit()
        flash("Withdrawn successfully.")

    return redirect(request.referrer)



@app.route("/profile")
@student_login_required
def profile():

    student = Student.query.filter_by(student_id=session['user']).first()

    club_name = student.club.name if student.club else "Not Joined"
    total_participated = len(student.participations)
    completed = student.completed_activities
    
    return render_template(
        "profile.html",
        student=student,
        club_name=club_name,
        total_participated=total_participated,
        completed=completed
    )



if __name__ == "__main__":
    app.run(debug=True)