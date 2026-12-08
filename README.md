# Virtual Classroom and LMS Platform

## Project Overview
The Virtual Classroom and LMS Platform is a web-based application developed to manage online learning activities. It provides separate dashboards for Students, Teachers, and Admins.

## Features

### Student
- Student registration and login
- Browse and enroll in courses
- View enrolled courses
- View and submit assignments
- Check performance prediction

### Teacher
- Create and manage courses
- View enrolled students
- Create assignments
- Review student submissions
- Provide grades and feedback
- View course analytics

### Admin
- View total students, teachers, courses, and assignments
- View registered student and teacher details

## Technologies Used
- Python
- Flask
- HTML
- CSS
- JavaScript
- SQLite Database
- Plotly
- K-Nearest Neighbors (KNN)

## Machine Learning
The project uses a KNN-based approach to estimate student performance using attendance, quiz marks, assignment completion, and study hours.

## Project Structure
- `app.py` – Main Flask application
- `ml_model.py` – Student performance prediction logic
- `student_performance.csv` – Sample student performance dataset
- `templates/` – HTML templates
- `static/` – CSS, JavaScript, and other static files
- `requirements.txt` – Project dependencies

## How to Run Locally

1. Install Python.
2. Install the required packages:

```bash
pip install -r requirements.txt
```

3. Run the application:

```bash
python app.py
```

4. Open `http://127.0.0.1:5000` in your browser.

## Project Purpose
The main purpose of this project is to simplify classroom management, course handling, assignment submission, and student performance monitoring through a single web-based platform.
