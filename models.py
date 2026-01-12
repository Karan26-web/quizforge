from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db
from datetime import datetime


class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    email = db.Column(db.String(50), unique=True, nullable=False)
    full_name = db.Column(db.String(50), nullable=False)
    role = db.Column(db.Enum('admin', 'student'), nullable=False)
    qualification = db.Column(db.String(100), nullable=False)
    dob = db.Column(db.Date, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    email_verified = db.Column(db.Boolean, default=False)
    verification_token = db.Column(db.String(100))
    token_generated_at = db.Column(db.DateTime)

    # Define relationships with back_populates
    quiz_attempts = db.relationship('UserQuiz', back_populates='student', lazy=True)
    progress_records = db.relationship('UserProgress', back_populates='student', lazy=True)
    created_quizzes = db.relationship('Quiz', backref='creator', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def is_admin(self):
        return self.role == 'admin'
    
    def is_student(self):
        return self.role == 'student'
    
    def generate_verification_token(self):
        import secrets
        self.verification_token = secrets.token_urlsafe(32)
        self.token_generated_at = datetime.utcnow()
        return self.verification_token

class Subject(db.Model):
    __tablename__ = 'subjects'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text)
    chapters = db.relationship('Chapter', backref='subject', lazy=True)
    quizzes = db.relationship('Quiz', backref='subject', lazy=True)

class Chapter(db.Model):
    __tablename__ = 'chapters'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id'), nullable=False)
    quizzes = db.relationship('Quiz', backref='chapter', lazy=True)

class Quiz(db.Model):
    __tablename__ = 'quizzes'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id'), nullable=False)
    chapter_id = db.Column(db.Integer, db.ForeignKey('chapters.id'), nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    duration_minutes = db.Column(db.Integer, nullable=False)  # duration in minutes
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Define relationships with back_populates
    questions = db.relationship('Question', backref='quiz', lazy=True)
    attempts = db.relationship('UserQuiz', back_populates='quiz', lazy=True)

class Question(db.Model):
    __tablename__ = 'questions'
    id = db.Column(db.Integer, primary_key=True)
    quiz_id = db.Column(db.Integer, db.ForeignKey('quizzes.id'), nullable=False)
    question_text = db.Column(db.Text, nullable=False)
    option_1 = db.Column(db.String(200), nullable=False)
    option_2 = db.Column(db.String(200), nullable=False)
    option_3 = db.Column(db.String(200), nullable=False)
    option_4 = db.Column(db.String(200), nullable=False)
    correct_option = db.Column(db.Integer, nullable=False)  # Index of the correct option (1-4)
    
    def __init__(self, quiz_id, text, options, correct_option):
        self.quiz_id = quiz_id
        self.question_text = text
        if len(options) >= 4:  # Ensure we have all 4 options
            self.option_1 = options[0]
            self.option_2 = options[1]
            self.option_3 = options[2]
            self.option_4 = options[3]
        self.correct_option = correct_option + 1  # Convert 0-based index to 1-based

class UserQuiz(db.Model):
    __tablename__ = 'user_quizzes'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id', name='fk_user_quiz_student'), nullable=False)
    quiz_id = db.Column(db.Integer, db.ForeignKey('quizzes.id', name='fk_user_quiz_quiz'), nullable=False)
    score = db.Column(db.Float, nullable=True)
    start_time = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime, nullable=True)
    status = db.Column(db.String(20), default='not_started')  # not_started, in_progress, completed, abandoned

    # Define relationships - using back_populates to avoid conflicts
    quiz = db.relationship('Quiz', back_populates='attempts', lazy=True)
    student = db.relationship('User', back_populates='quiz_attempts', lazy=True)
    answers = db.relationship('UserAnswer', back_populates='quiz_attempt', lazy=True)

    def __init__(self, student_id, quiz_id):
        self.student_id = student_id
        self.quiz_id = quiz_id
        self.start_time = datetime.utcnow()
        self.status = 'in_progress'

class UserAnswer(db.Model):
    __tablename__ = 'user_answers'
    id = db.Column(db.Integer, primary_key=True)
    user_quiz_id = db.Column(db.Integer, db.ForeignKey('user_quizzes.id', name='fk_user_answer_quiz'), nullable=False)
    question_id = db.Column(db.Integer, db.ForeignKey('questions.id', name='fk_user_answer_question'), nullable=False)
    selected_option = db.Column(db.Integer)
    is_correct = db.Column(db.Boolean)

    # Define relationships with back_populates
    quiz_attempt = db.relationship('UserQuiz', back_populates='answers', lazy=True)
    question = db.relationship('Question', backref='user_answers', lazy=True)

class UserProgress(db.Model):
    __tablename__ = 'user_progress'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id', name='fk_user_progress_student'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id', name='fk_user_progress_subject'), nullable=False)
    total_quizzes_attempted = db.Column(db.Integer, default=0, nullable=False)
    total_quizzes_completed = db.Column(db.Integer, default=0, nullable=False)
    average_score = db.Column(db.Float, default=0.0, nullable=False)
    last_updated = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Define relationships with back_populates
    student = db.relationship('User', back_populates='progress_records', lazy=True)
    subject = db.relationship('Subject', backref='student_progress', lazy=True)

    def __init__(self, student_id, subject_id):
        self.student_id = student_id
        self.subject_id = subject_id
        self.total_quizzes_attempted = 0
        self.total_quizzes_completed = 0
        self.average_score = 0.0
        self.last_updated = datetime.utcnow()
