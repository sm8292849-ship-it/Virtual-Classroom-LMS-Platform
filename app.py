from ml_model import predict_student_score
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import plotly.graph_objects as go

app = Flask(__name__)
app.secret_key = "lms-development-secret-key"

DATABASE = "lms.db"


def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def create_tables():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            teacher_id INTEGER
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS enrollments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER,
            course_id INTEGER
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assignments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id INTEGER,
            teacher_id INTEGER,
            title TEXT NOT NULL,
            description TEXT,
            due_date TEXT,
            FOREIGN KEY (course_id) REFERENCES courses(id),
            FOREIGN KEY (teacher_id) REFERENCES users(id)
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assignment_submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            assignment_id INTEGER,
            student_id INTEGER,
            answer TEXT,
            submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            grade TEXT,
            feedback TEXT
        )
    """)
    conn.commit()
    conn.close()


@app.route("/")
def home():
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        role = request.form["role"]

        if role not in ["student", "teacher"]:
            flash("Invalid role selected.")
            return redirect(url_for("register"))

        hashed_password = generate_password_hash(password)

        conn = get_db_connection()

        try:
            conn.execute(
                "INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
                (name, email, hashed_password, role)
            )
            conn.commit()
            flash("Registration successful! Please login.")

        except sqlite3.IntegrityError:
            flash("Email already registered.")

        finally:
            conn.close()

        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        conn = get_db_connection()
        user = conn.execute(
            "SELECT * FROM users WHERE email = ?", (email,)
        ).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            session["role"] = user["role"]

            return redirect(url_for("dashboard"))

        flash("Invalid email or password.")

    return render_template("login.html")


@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] == "admin":
        return redirect(url_for("admin_dashboard"))

    return render_template(
        "dashboard.html",
        name=session["name"],
        role=session["role"]
    )


@app.route("/create_course", methods=["GET", "POST"])
def create_course():
    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "teacher":
        return "Access denied! Only teachers can create courses.", 403

    if request.method == "POST":
        title = request.form["title"]
        description = request.form["description"]

        conn = get_db_connection()

        conn.execute(
            "INSERT INTO courses (title, description, teacher_id) VALUES (?, ?, ?)",
            (title, description, session["user_id"])
        )

        conn.commit()
        conn.close()

        flash("Course created successfully!")
        return redirect(url_for("create_course"))

    return render_template("create_course.html")

@app.route("/courses")
def courses():
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()

    all_courses = conn.execute("""
        SELECT courses.*, users.name AS teacher_name
        FROM courses
        LEFT JOIN users ON courses.teacher_id = users.id
    """).fetchall()

    conn.close()

    return render_template("courses.html", courses=all_courses)
@app.route("/enroll/<int:course_id>", methods=["POST"])
def enroll(course_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "student":
        flash("Only students can enroll in courses.")
        return redirect(url_for("courses"))

    conn = get_db_connection()

    existing = conn.execute(
        "SELECT * FROM enrollments WHERE student_id = ? AND course_id = ?",
        (session["user_id"], course_id)
    ).fetchone()

    if existing:
        flash("You are already enrolled in this course.")
    else:
        conn.execute(
            "INSERT INTO enrollments (student_id, course_id) VALUES (?, ?)",
            (session["user_id"], course_id)
        )
        conn.commit()
        flash("Successfully enrolled in the course!")

    conn.close()

    return redirect(url_for("courses"))

@app.route("/my_courses")
def my_courses():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "student":
        return redirect(url_for("dashboard"))

    conn = get_db_connection()

    courses = conn.execute("""
        SELECT courses.*, users.name AS teacher_name
        FROM enrollments
        JOIN courses ON enrollments.course_id = courses.id
        LEFT JOIN users ON courses.teacher_id = users.id
        WHERE enrollments.student_id = ?
    """, (session["user_id"],)).fetchall()

    conn.close()

    return render_template("my_courses.html", courses=courses)
@app.route("/student_assignments")
def student_assignments():
    if "user_id" not in session or session["role"] != "student":
        return redirect(url_for("login"))

    conn = get_db_connection()

    assignments = conn.execute("""
        SELECT assignments.*, courses.title AS course_title
        FROM assignments
        JOIN courses ON assignments.course_id = courses.id
        JOIN enrollments ON courses.id = enrollments.course_id
        WHERE enrollments.student_id = ?
    """, (session["user_id"],)).fetchall()

    conn.close()

    return render_template("student_assignments.html",
  assignments=assignments)

@app.route("/submit_assignment/<int:assignment_id>", methods=["POST"])
def submit_assignment(assignment_id):
    if "user_id" not in session or session["role"] != "student":
        return redirect(url_for("login"))

    answer = request.form.get("answer")

    if not answer:
        flash("Please write your answer.")
        return redirect(url_for("student_assignments"))

    conn = get_db_connection()

    assignment = conn.execute("""
        SELECT assignments.id
        FROM assignments
        JOIN enrollments
        ON assignments.course_id = enrollments.course_id
        WHERE assignments.id = ? AND enrollments.student_id = ?
    """, (assignment_id, session["user_id"])).fetchone()

    if assignment:
        conn.execute("""
            INSERT INTO assignment_submissions
            (assignment_id, student_id, answer)
            VALUES (?, ?, ?)
        """, (assignment_id, session["user_id"], answer))
        conn.commit()
        flash("Assignment submitted successfully!")
    else:
        flash("Assignment not found.")

    conn.close()
    return redirect(url_for("student_assignments"))

@app.route("/teacher_submissions/<int:course_id>")
def teacher_submissions(course_id):
    if "user_id" not in session or session["role"] != "teacher":
        return redirect(url_for("login"))

    conn = get_db_connection()

    submissions = conn.execute("""
        SELECT assignment_submissions.*, 
               users.name AS student_name,
               assignments.title AS assignment_title
        FROM assignment_submissions
        JOIN users ON assignment_submissions.student_id = users.id
        JOIN assignments ON assignment_submissions.assignment_id = assignments.id
        JOIN courses ON assignments.course_id = courses.id
        WHERE courses.id = ? AND courses.teacher_id = ?
    """, (course_id, session["user_id"])).fetchall()

    conn.close()

    return render_template(
        "teacher_submissions.html",
        submissions=submissions,
        course_id=course_id
    )

@app.route("/grade_submission/<int:submission_id>", methods=["POST"])
def grade_submission(submission_id):
    if "user_id" not in session or session["role"] != "teacher":
        return redirect(url_for("login"))

    grade = request.form.get("grade")
    feedback = request.form.get("feedback")

    conn = get_db_connection()

    conn.execute("""
        UPDATE assignment_submissions
        SET grade = ?, feedback = ?
        WHERE id = ?
        AND assignment_id IN (
            SELECT id FROM assignments WHERE teacher_id = ?
        )
    """, (grade, feedback, submission_id, session["user_id"]))

    conn.commit()
    conn.close()

    flash("Grade and feedback saved successfully!")
    return redirect(request.referrer or url_for("teacher_courses"))

@app.route("/teacher_courses")
def teacher_courses():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "teacher":
        return redirect(url_for("dashboard"))

    conn = get_db_connection()

    courses = conn.execute("""
        SELECT * FROM courses
        WHERE teacher_id = ?
    """, (session["user_id"],)).fetchall()

    conn.close()

    return render_template("teacher_courses.html", courses=courses)

@app.route("/course_students/<int:course_id>")
def course_students(course_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "teacher":
        return redirect(url_for("dashboard"))

    conn = get_db_connection()

    course = conn.execute("""
        SELECT * FROM courses
        WHERE id = ? AND teacher_id = ?
    """, (course_id, session["user_id"])).fetchone()

    if course is None:
        conn.close()
        flash("Course not found.")
        return redirect(url_for("teacher_courses"))

    students = conn.execute("""
        SELECT users.id, users.name, users.email
        FROM enrollments
        JOIN users ON enrollments.student_id = users.id
        WHERE enrollments.course_id = ?
    """, (course_id,)).fetchall()

    conn.close()

    return render_template(
        "course_students.html",
        course=course,
        students=students
    )

@app.route("/create_assignment/<int:course_id>", methods=["GET", "POST"])
def create_assignment(course_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session["role"] != "teacher":
        return redirect(url_for("dashboard"))

    conn = get_db_connection()

    course = conn.execute(
        "SELECT * FROM courses WHERE id = ? AND teacher_id = ?",
        (course_id, session["user_id"])
    ).fetchone()

    if course is None:
        conn.close()
        return "Course not found!", 404

    if request.method == "POST":
        title = request.form["title"]
        description = request.form["description"]
        due_date = request.form["due_date"]

        conn.execute("""
            INSERT INTO assignments
            (course_id, teacher_id, title, description, due_date)
            VALUES (?, ?, ?, ?, ?)
        """, (course_id, session["user_id"], title, description, due_date))

        conn.commit()
        conn.close()

        flash("Assignment created successfully!")
        return redirect(url_for("create_assignment", course_id=course_id))

    conn.close()

    return render_template("create_assignment.html", course=course)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))



@app.route("/analytics")
def analytics():
    if "user_id" not in session or session["role"] != "teacher":
        return redirect(url_for("login"))

    conn = get_db_connection()

    data = conn.execute("""
        SELECT
            courses.title AS course_name,
            COUNT(DISTINCT enrollments.student_id) AS total_students,
            COUNT(DISTINCT assignments.id) AS total_assignments,
            COUNT(DISTINCT assignment_submissions.id) AS total_submissions
        FROM courses
        LEFT JOIN enrollments
            ON courses.id = enrollments.course_id
        LEFT JOIN assignments
            ON courses.id = assignments.course_id
        LEFT JOIN assignment_submissions
            ON assignments.id = assignment_submissions.assignment_id
        WHERE courses.teacher_id = ?
        GROUP BY courses.id
    """, (session["user_id"],)).fetchall()

    conn.close()

    chart = go.Figure(data=[
        go.Bar(
            x=[item["course_name"] for item in data],
            y=[item["total_students"] for item in data],
            name="Students"
        )
    ])

    chart.update_layout(
        title="Students Enrolled in Each Course",
        xaxis_title="Courses",
        yaxis_title="Number of Students"
    )

    chart_html = chart.to_html(
        full_html=False,
        include_plotlyjs="cdn"
    )

    return render_template(
        "analytics.html",
        data=data,
        chart_html=chart_html
    )
@app.route("/admin_dashboard")
def admin_dashboard():
    if "user_id" not in session or session["role"] != "admin":
        return redirect(url_for("login"))

    conn = get_db_connection()

    total_students = conn.execute(
        "SELECT COUNT(*) FROM users WHERE role='student'"
    ).fetchone()[0]

    total_teachers = conn.execute(
        "SELECT COUNT(*) FROM users WHERE role='teacher'"
    ).fetchone()[0]

    total_courses = conn.execute(
        "SELECT COUNT(*) FROM courses"
    ).fetchone()[0]

    total_assignments = conn.execute(
        "SELECT COUNT(*) FROM assignments"
    ).fetchone()[0]

    students = conn.execute(
        "SELECT name, email FROM users WHERE role='student'"
    ).fetchall()

    teachers = conn.execute(
        "SELECT name, email FROM users WHERE role='teacher'"
    ).fetchall()

    conn.close()

    return render_template(
        "admin_dashboard.html",
        total_students=total_students,
        total_teachers=total_teachers,
        total_courses=total_courses,
        total_assignments=total_assignments,
        students=students,
        teachers=teachers
    )
@app.route("/performance_prediction", methods=["GET", "POST"])
def performance_prediction():

    if "user_id" not in session:
        return redirect(url_for("login"))

    prediction = None
    performance = None

    if request.method == "POST":
        attendance = float(request.form["attendance"])
        quiz = float(request.form["quiz_marks"])
        assignment = float(request.form["assignment_completion"])
        hours = float(request.form["study_hours"])

        prediction = predict_student_score(
            attendance, quiz, assignment, hours
        )

        if prediction >= 75:
            performance = "High"
        elif prediction >= 50:
            performance = "Medium"
        else:
            performance = "Low"

    return render_template(
        "performance_prediction.html",
        prediction=prediction,
        performance=performance
    )


if __name__ == "__main__":
    create_tables()
    app.run(debug=True)