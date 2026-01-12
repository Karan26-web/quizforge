from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify, session
from flask_login import login_required, current_user
from models import Subject, Chapter, Quiz, Question, UserQuiz, UserAnswer, UserProgress, User
from extensions import db, csrf, cache
from flask_wtf import FlaskForm
from flask_wtf.csrf import generate_csrf, validate_csrf
from datetime import datetime, timedelta
from functools import wraps
from sqlalchemy import func

student_bp = Blueprint('student', __name__)

def student_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_student():
            flash('Please log in as a student to access this page.', 'danger')
            return redirect(url_for('main.login'))
        return f(*args, **kwargs)
    return decorated_function

class StartQuizForm(FlaskForm):
    pass  # We only need this for CSRF protection

@student_bp.route('/dashboard')
@login_required
@student_required
def dashboard():
    try:
        if not current_user.is_authenticated:
            print("User not authenticated in student dashboard")  # Debug print
            return redirect(url_for('main.login'))
            
        if not current_user.is_student():
            print(f"Non-student user attempting to access student dashboard: {current_user.role}")  # Debug print
            flash('Access denied. Student access only.', 'danger')
            return redirect(url_for('main.login'))

        print(f"Loading dashboard for student: {current_user.email}")  # Debug print
        
        # Get upcoming quizzes
        upcoming_quizzes = Quiz.query.filter(
            Quiz.start_time > datetime.now(),
            Quiz.is_active == True
        ).order_by(Quiz.start_time).limit(5).all()
        
        # Get completed quizzes with scores
        completed_quizzes = UserQuiz.query.filter_by(
            student_id=current_user.id,
            status='completed'
        ).all()
        
        # Get recent quiz scores and ensure score is not None
        recent_scores = UserQuiz.query.filter_by(
            student_id=current_user.id,
            status='completed'
        ).order_by(UserQuiz.completed_at.desc()).limit(5).all()
        
        # Calculate average score, handling None values
        if completed_quizzes:
            valid_scores = [quiz.score for quiz in completed_quizzes if quiz.score is not None]
            average_score = sum(valid_scores) / len(valid_scores) if valid_scores else 0
        else:
            average_score = 0
        
        form = StartQuizForm()
        return render_template('student/dashboard.html',
                             upcoming_quizzes=upcoming_quizzes,
                             completed_quizzes=completed_quizzes,
                             recent_scores=recent_scores,
                             average_score=average_score,
                             form=form)
    except Exception as e:
        print(f"Dashboard error: {str(e)}")  # Debug print
        flash('Error loading dashboard data.', 'danger')
        session.clear()  # Clear potentially corrupted session
        return redirect(url_for('main.login'))

@student_bp.route('/quizzes')
@login_required
@student_required
def list_quizzes():
    print("Fetching available quizzes...")  # Debug print
    current_time = datetime.now()
    print(f"Current time: {current_time}")  # Debug print
    
    # Get all quizzes first
    all_quizzes = Quiz.query.all()
    print(f"Total quizzes in database: {len(all_quizzes)}")  # Debug print
    
    # Only filter by active status
    quizzes = Quiz.query.filter(
        Quiz.is_active == True
    ).order_by(Quiz.start_time).all()
    
    print(f"Available quizzes: {len(quizzes)}")  # Debug print
    
    # Show details of each quiz
    for quiz in quizzes:
        print(f"Quiz: {quiz.title}")
        print(f"Start time: {quiz.start_time}")
        print(f"Is active: {quiz.is_active}")
        print("---")
    
    form = StartQuizForm()
    return render_template('student/quizzes.html', quizzes=quizzes, form=form)

@student_bp.route('/quiz/<int:quiz_id>/start', methods=['POST'])
@login_required
@student_required
def start_quiz(quiz_id):
    form = StartQuizForm()
    if not form.validate_on_submit():
        flash('Invalid form submission.', 'danger')
        return redirect(url_for('student.list_quizzes'))
        
    try:
        quiz = Quiz.query.get_or_404(quiz_id)
        print(f"Starting quiz: {quiz.title}")  # Debug print
        print(f"Quiz start time: {quiz.start_time}")  # Debug print
        print(f"Current time: {datetime.utcnow()}")  # Debug print
        print(f"Quiz is active: {quiz.is_active}")  # Debug print
        
        # Only check if quiz is active
        if not quiz.is_active:
            flash('This quiz is not available.', 'warning')
            return redirect(url_for('student.list_quizzes'))
        
        # Check if student has already attempted this quiz
        existing_attempt = UserQuiz.query.filter_by(
            student_id=current_user.id,
            quiz_id=quiz_id,
            status='completed'
        ).first()
        
        if existing_attempt:
            flash('You have already completed this quiz.', 'warning')
            return redirect(url_for('student.quiz_result', attempt_id=existing_attempt.id))
        
        # Check for in-progress attempt
        in_progress = UserQuiz.query.filter_by(
            student_id=current_user.id,
            quiz_id=quiz_id,
            status='in_progress'
        ).first()
        
        if in_progress:
            print(f"Found in-progress attempt: {in_progress.id}")  # Debug print
            # Check if the attempt has expired
            time_elapsed = datetime.utcnow() - in_progress.start_time
            if time_elapsed > timedelta(minutes=quiz.duration_minutes):
                in_progress.status = 'abandoned'
                db.session.commit()
                print("Previous attempt marked as abandoned")  # Debug print
            else:
                return redirect(url_for('student.take_quiz', attempt_id=in_progress.id))
        
        # Create new attempt - using the correct initialization
        attempt = UserQuiz(student_id=current_user.id, quiz_id=quiz_id)
        db.session.add(attempt)
        db.session.commit()
        print(f"Created new attempt: {attempt.id}")  # Debug print
        
        return redirect(url_for('student.take_quiz', attempt_id=attempt.id))
    except Exception as e:
        print(f"Error starting quiz: {str(e)}")  # Debug print
        flash('Error starting quiz.', 'danger')
        return redirect(url_for('student.list_quizzes'))

@student_bp.route('/quiz/attempt/<int:attempt_id>')
@login_required
@student_required
def take_quiz(attempt_id):
    attempt = UserQuiz.query.get_or_404(attempt_id)
    print(f"Loading quiz attempt: {attempt_id}")  # Debug print
    print(f"Quiz ID: {attempt.quiz_id}")  # Debug print
    print(f"Quiz title: {attempt.quiz.title}")  # Debug print
    print(f"Number of questions: {len(attempt.quiz.questions)}")  # Debug print
    
    # Print each question for debugging
    for q in attempt.quiz.questions:
        print(f"Question {q.id}: {q.question_text}")
        print(f"Options: {q.option_1}, {q.option_2}, {q.option_3}, {q.option_4}")
        print(f"Correct option: {q.correct_option}")
        print("---")
    
    # Ensure the attempt belongs to the current user
    if attempt.student_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('student.list_quizzes'))
    
    # Check if the quiz time has expired
    time_elapsed = datetime.utcnow() - attempt.start_time
    if time_elapsed > timedelta(minutes=attempt.quiz.duration_minutes):
        if attempt.status == 'in_progress':
            attempt.status = 'abandoned'
            db.session.commit()
        flash('Quiz time has expired.', 'warning')
        return redirect(url_for('student.quiz_result', attempt_id=attempt.id))
    
    form = StartQuizForm()  # Create form instance for CSRF token
    return render_template('student/take_quiz.html',
                         attempt=attempt,
                         remaining_seconds=attempt.quiz.duration_minutes * 60 - time_elapsed.seconds,
                         form=form)

@student_bp.route('/quiz/attempt/<int:attempt_id>/submit', methods=['POST'])
@login_required
@student_required
def submit_quiz(attempt_id):
    try:
        attempt = UserQuiz.query.get_or_404(attempt_id)
        print(f"Submitting quiz attempt: {attempt_id}")  # Debug print
        
        # Ensure the attempt belongs to the current user
        if attempt.student_id != current_user.id:
            print("Access denied: attempt does not belong to current user")  # Debug print
            return jsonify({'error': 'Access denied'}), 403
        
        # Check if the quiz has expired
        time_elapsed = datetime.utcnow() - attempt.start_time
        if time_elapsed > timedelta(minutes=attempt.quiz.duration_minutes):
            print("Quiz time has expired")  # Debug print
            attempt.status = 'abandoned'
            db.session.commit()
            return jsonify({
                'error': 'Quiz time has expired',
                'redirect_url': url_for('student.quiz_result', attempt_id=attempt.id)
            }), 400
        
        # Validate CSRF token
        try:
            csrf_token = request.headers.get('X-CSRFToken')
            if not csrf_token:
                return jsonify({'error': 'CSRF token missing'}), 400
            validate_csrf(csrf_token)
        except Exception as e:
            print(f"CSRF validation error: {str(e)}")  # Debug print
            return jsonify({'error': 'Invalid CSRF token'}), 400
        
        data = request.get_json()
        if not data:
            print("No data received in request")  # Debug print
            return jsonify({'error': 'No data received'}), 400
            
        answers = data.get('answers', {})
        print(f"Received answers: {answers}")  # Debug print
        
        total_questions = len(attempt.quiz.questions)
        if total_questions == 0:
            print("No questions found in quiz")  # Debug print
            return jsonify({'error': 'No questions found in quiz'}), 400
            
        print(f"Total questions: {total_questions}")  # Debug print
        correct_answers = 0
        
        # Clear any existing answers
        UserAnswer.query.filter_by(user_quiz_id=attempt.id).delete()
        
        for question in attempt.quiz.questions:
            selected_option = int(answers.get(str(question.id), 0))
            is_correct = selected_option == question.correct_option
            print(f"Question {question.id}: selected={selected_option}, correct={question.correct_option}")  # Debug print
            
            if is_correct:
                correct_answers += 1
                
            answer = UserAnswer(
                user_quiz_id=attempt.id,
                question_id=question.id,
                selected_option=selected_option,
                is_correct=is_correct
            )
            db.session.add(answer)
        
        # Calculate score as percentage
        attempt.score = (correct_answers / total_questions) * 100 if total_questions > 0 else 0
        attempt.completed_at = datetime.utcnow()  # Use completed_at instead of end_time
        attempt.status = 'completed'
        print(f"Score: {attempt.score}% ({correct_answers}/{total_questions} correct)")  # Debug print
        
        # Update user progress
        progress = UserProgress.query.filter_by(
            student_id=current_user.id,
            subject_id=attempt.quiz.subject_id
        ).first()
        
        if not progress:
            progress = UserProgress(
                student_id=current_user.id,
                subject_id=attempt.quiz.subject_id
            )
            db.session.add(progress)
            db.session.flush()  # Ensure the progress record is created
        
        # Update progress statistics
        progress.total_quizzes_attempted = (progress.total_quizzes_attempted or 0) + 1
        progress.total_quizzes_completed = (progress.total_quizzes_completed or 0) + 1
        
        # Safely calculate new average score
        old_total = (progress.average_score or 0.0) * (progress.total_quizzes_completed - 1)
        new_total = old_total + (attempt.score or 0.0)
        progress.average_score = new_total / progress.total_quizzes_completed if progress.total_quizzes_completed > 0 else 0.0
        progress.last_updated = datetime.utcnow()
        
        db.session.commit()
        print("Quiz submitted successfully")  # Debug print
        
        return jsonify({
            'message': 'Quiz submitted successfully',
            'redirect_url': url_for('student.quiz_result', attempt_id=attempt.id)
        })
        
    except Exception as e:
        print(f"Error submitting quiz: {str(e)}")  # Debug print
        db.session.rollback()
        return jsonify({'error': f'Error submitting quiz: {str(e)}'}), 500

@student_bp.route('/quiz/result/<int:attempt_id>')
@login_required
@student_required
def quiz_result(attempt_id):
    attempt = UserQuiz.query.get_or_404(attempt_id)
    
    # Ensure the attempt belongs to the current user
    if attempt.student_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('student.list_quizzes'))
    
    return render_template('student/quiz_result.html', attempt=attempt)

@student_bp.route('/progress')
@login_required
@student_required
def view_progress():
    try:
        print("Loading progress data for student:", current_user.id)  # Debug print
        
        # Get progress records and serialize them
        progress_records = UserProgress.query.filter_by(
            student_id=current_user.id
        ).all()
        
        print(f"Found {len(progress_records)} progress records")  # Debug print
        
        # Convert progress records to a list of dictionaries
        progress_data = []
        for record in progress_records:
            try:
                progress_data.append({
                    'subject_name': record.subject.name if record.subject else 'Unknown Subject',
                    'total_quizzes_attempted': record.total_quizzes_attempted or 0,
                    'total_quizzes_completed': record.total_quizzes_completed or 0,
                    'average_score': float(record.average_score or 0),
                    'last_updated': record.last_updated.strftime('%Y-%m-%d %H:%M') if record.last_updated else None
                })
            except Exception as e:
                print(f"Error processing record {record.id}: {str(e)}")  # Debug print
                continue
        
        print(f"Processed {len(progress_data)} records successfully")  # Debug print
        
        return render_template('student/progress.html', 
                             progress=progress_data,
                             current_user=current_user)
    except Exception as e:
        print(f"Error in view_progress: {str(e)}")  # Debug print
        flash('Error loading progress data. Please try again later.', 'danger')
        return redirect(url_for('student.dashboard'))

@student_bp.route('/leaderboard')
@login_required
@student_required
@cache.cached(timeout=300)  # Cache for 5 minutes
def leaderboard():
    """Display the student leaderboard"""
    # Get top performers based on average quiz scores
    top_performers = db.session.query(
        User,
        func.count(UserQuiz.id).label('quizzes_taken'),
        func.avg(UserQuiz.score).label('average_score')
    ).join(UserQuiz).filter(
        User.role == 'student',
        UserQuiz.status == 'completed'
    ).group_by(User.id).order_by(
        func.avg(UserQuiz.score).desc()
    ).limit(10).all()
    
    # Get user's rank
    user_stats = db.session.query(
        func.count(UserQuiz.id).label('quizzes_taken'),
        func.avg(UserQuiz.score).label('average_score')
    ).filter(
        UserQuiz.student_id == current_user.id,
        UserQuiz.status == 'completed'
    ).first()
    
    user_rank = db.session.query(
        func.count().label('rank')
    ).from_self().select_from(
        db.session.query(
            User.id,
            func.avg(UserQuiz.score).label('avg_score')
        ).join(UserQuiz).filter(
            User.role == 'student',
            UserQuiz.status == 'completed'
        ).group_by(User.id).having(
            func.avg(UserQuiz.score) > (user_stats.average_score if user_stats.average_score else 0)
        )
    ).scalar() + 1 if user_stats.quizzes_taken else None
    
    return render_template(
        'student/leaderboard.html',
        top_performers=top_performers,
        user_stats=user_stats,
        user_rank=user_rank
    ) 