from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify, session
from flask_login import login_required, current_user
from models import User, Subject, Chapter, Quiz, Question, UserQuiz, UserProgress, UserAnswer
from extensions import db, csrf
from forms import QuizForm
from datetime import datetime
from functools import wraps

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin():
            flash('You need to be an admin to access this page.', 'danger')
            return redirect(url_for('main.login'))
        return f(*args, **kwargs)
    return decorated_function

@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    try:
        if not current_user.is_authenticated:
            print("User not authenticated in admin dashboard")  # Debug print
            return redirect(url_for('main.login'))
            
        if not current_user.is_admin():
            print(f"Non-admin user attempting to access admin dashboard: {current_user.role}")  # Debug print
            flash('Access denied. Admin access only.', 'danger')
            return redirect(url_for('main.login'))

        print(f"Loading dashboard for admin: {current_user.email}")  # Debug print
        
        subjects = Subject.query.all()
        total_students = User.query.filter_by(role='student').count()
        total_quizzes = Quiz.query.count()
        
        return render_template('admin/dashboard.html', 
                             subjects=subjects,
                             total_students=total_students,
                             total_quizzes=total_quizzes)
    except Exception as e:
        print(f"Admin dashboard error: {str(e)}")  # Debug print
        flash('Error loading dashboard data.', 'danger')
        session.clear()  # Clear potentially corrupted session
        return redirect(url_for('main.login'))

@admin_bp.route('/subjects', methods=['GET', 'POST'])
@login_required
@admin_required
def manage_subjects():
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        
        if Subject.query.filter_by(name=name).first():
            flash('Subject already exists!', 'danger')
        else:
            subject = Subject(
                name=name,
                description=description
            )
            db.session.add(subject)
            db.session.commit()
            flash('Subject added successfully!', 'success')
        
    subjects = Subject.query.all()
    return render_template('admin/subjects.html', subjects=subjects)

@admin_bp.route('/subjects/<int:subject_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_subject(subject_id):
    subject = Subject.query.get_or_404(subject_id)
    try:
        # Check if subject has any chapters
        if subject.chapters:
            flash(f'Cannot delete subject "{subject.name}". Please delete all chapters first.', 'danger')
            return redirect(url_for('admin.manage_subjects'))
            
        # Check if subject has any quizzes
        if subject.quizzes:
            flash(f'Cannot delete subject "{subject.name}". Please delete all quizzes first.', 'danger')
            return redirect(url_for('admin.manage_subjects'))
            
        # Delete associated user progress records first
        UserProgress.query.filter_by(subject_id=subject_id).delete()
            
        # If no dependencies, proceed with deletion
        db.session.on.delete(subject)
        db.session.commit()
        flash(f'Subject "{subject.name}" deleted successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        print(f"Error deleting subject: {str(e)}")  # For debugging
        flash(f'Error deleting subject "{subject.name}". Please try again.', 'danger')
    return redirect(url_for('admin.manage_subjects'))

@admin_bp.route('/chapters/<int:subject_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def manage_chapters(subject_id):
    subject = Subject.query.get_or_404(subject_id)
    
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        
        chapter = Chapter(
            name=name,
            description=description,
            subject_id=subject_id
        )
        db.session.add(chapter)
        db.session.commit()
        flash('Chapter added successfully!', 'success')
        
    chapters = Chapter.query.filter_by(subject_id=subject_id).all()
    return render_template('admin/chapters.html', subject=subject, chapters=chapters)

@admin_bp.route('/chapters/<int:chapter_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_chapter(chapter_id):
    chapter = Chapter.query.get_or_404(chapter_id)
    subject_id = chapter.subject_id
    try:
        db.session.delete(chapter)
        db.session.commit()
        flash('Chapter deleted successfully!', 'success')
    except:
        flash('Cannot delete chapter. Please delete associated quizzes first.', 'danger')
    return redirect(url_for('admin.manage_chapters', subject_id=subject_id))

@admin_bp.route('/create-quiz', methods=['GET', 'POST'])
@login_required
@admin_required
def create_quiz():
    form = QuizForm()
    
    # Get all subjects for initial load
    subjects = Subject.query.all()
    form.subject_id.choices = [(s.id, s.name) for s in subjects]
    
    # Check if chapter_id is provided in the URL
    chapter_id = request.args.get('chapter_id', type=int)
    if chapter_id:
        chapter = Chapter.query.get(chapter_id)
        if chapter:
            # Set the subject_id and chapter_id in the form
            form.subject_id.data = chapter.subject_id
            # Get chapters for this subject
            chapters = Chapter.query.filter_by(subject_id=chapter.subject_id).all()
            form.chapter_id.choices = [(c.id, c.name) for c in chapters]
            form.chapter_id.data = chapter_id
    # If subject is selected, populate chapters
    elif form.subject_id.data:
        chapters = Chapter.query.filter_by(subject_id=form.subject_id.data).all()
        form.chapter_id.choices = [(c.id, c.name) for c in chapters]
    else:
        form.chapter_id.choices = [(0, 'Select Subject First')]
    
    if form.validate_on_submit():
        try:
            # Convert the datetime to UTC for storage
            start_time = form.start_time.data
            
            quiz = Quiz(
                title=form.title.data,
                description=form.description.data,
                subject_id=form.subject_id.data,
                chapter_id=form.chapter_id.data,
                start_time=start_time,
                duration_minutes=form.duration.data,
                is_active=True,
                created_by=current_user.id
            )
            db.session.add(quiz)
            db.session.flush()  # Get the quiz ID without committing

            # Process questions and options from the form data
            questions_data = request.form.to_dict(flat=False)
            question_count = len([k for k in questions_data.keys() if k.startswith('questions[') and k.endswith('[text]')])

            for i in range(question_count):
                question_text = questions_data.get(f'questions[{i}][text]')[0]
                options = []
                # Get all options for this question
                option_keys = [k for k in questions_data.keys() if k.startswith(f'questions[{i}][options]')]
                option_keys.sort()  # Ensure options are in order
                for key in option_keys:
                    options.append(questions_data[key][0])
                
                if len(options) < 4:
                    flash('Each question must have exactly 4 options.', 'danger')
                    return render_template('admin/create_quiz.html', form=form)

                correct_option = int(questions_data.get(f'questions[{i}][correct_option]')[0])

                # Create question
                question = Question(
                    quiz_id=quiz.id,
                    text=question_text,
                    options=options,
                    correct_option=correct_option
                )
                db.session.add(question)

            db.session.commit()
            flash('Quiz created successfully with questions!', 'success')
            return redirect(url_for('admin.list_quizzes'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error creating quiz: {str(e)}', 'danger')
            print(f"Error: {str(e)}")  # For debugging
    
    # If there are form errors, print them for debugging
    if form.errors:
        print("Form errors:", form.errors)
    
    return render_template('admin/create_quiz.html', form=form)

@admin_bp.route('/get_chapters/<int:subject_id>')
@login_required
@admin_required
def get_chapters(subject_id):
    try:
        chapters = Chapter.query.filter_by(subject_id=subject_id).all()
        chapters_data = [{'id': chapter.id, 'name': chapter.name} for chapter in chapters]
        return jsonify(chapters_data)
    except Exception as e:
        return jsonify([]), 500

@admin_bp.route('/quizzes')
@login_required
@admin_required
def list_quizzes():
    quizzes = Quiz.query.order_by(Quiz.created_at.desc()).all()
    return render_template('admin/quizzes.html', quizzes=quizzes)

@admin_bp.route('/quizzes/<int:quiz_id>/toggle', methods=['POST'])
@login_required
@admin_required
def toggle_quiz(quiz_id):
    try:
        quiz = Quiz.query.get_or_404(quiz_id)
        quiz.is_active = not quiz.is_active
        db.session.commit()
        
        status_msg = "activated" if quiz.is_active else "deactivated"
        flash(f'Quiz {status_msg} successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        print(f"Error toggling quiz: {str(e)}")  # Debug print
        flash('Error changing quiz status. Please try again.', 'danger')
    
    return redirect(url_for('admin.list_quizzes'))

@admin_bp.route('/quizzes/<int:quiz_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_quiz(quiz_id):
    try:
        quiz = Quiz.query.get_or_404(quiz_id)
        
        # Delete associated questions first
        Question.query.filter_by(quiz_id=quiz.id).delete()
        
        # Delete associated user answers and attempts
        for attempt in quiz.attempts:
            UserAnswer.query.filter_by(user_quiz_id=attempt.id).delete()
        UserQuiz.query.filter_by(quiz_id=quiz.id).delete()
        
        # Finally delete the quiz
        db.session.delete(quiz)
        db.session.commit()
        
        flash('Quiz deleted successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        print(f"Error deleting quiz: {str(e)}")  # Debug print
        flash('Error deleting quiz. Please try again.', 'danger')
    
    return redirect(url_for('admin.list_quizzes'))

@admin_bp.route('/analytics')
@login_required
@admin_required
def analytics():
    # Get overall statistics
    total_students = User.query.filter_by(role='student').count()
    total_quizzes = Quiz.query.count()
    total_attempts = UserQuiz.query.count()
    
    # Get subject-wise statistics
    subjects = Subject.query.all()
    subject_stats = []
    
    for subject in subjects:
        quizzes = Quiz.query.filter_by(subject_id=subject.id).all()
        total_subject_attempts = sum(len(quiz.attempts) for quiz in quizzes)
        avg_score = 0
        if total_subject_attempts > 0:
            total_score = sum(attempt.score or 0 for quiz in quizzes for attempt in quiz.attempts)
            avg_score = total_score / total_subject_attempts
            
        subject_stats.append({
            'name': subject.name,
            'total_quizzes': len(quizzes),
            'total_attempts': total_subject_attempts,
            'avg_score': round(avg_score, 2)
        })
    
    return render_template('admin/analytics.html',
                         total_students=total_students,
                         total_quizzes=total_quizzes,
                         total_attempts=total_attempts,
                         subject_stats=subject_stats)

@admin_bp.route('/quizzes/<int:quiz_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_quiz(quiz_id):
    quiz = Quiz.query.get_or_404(quiz_id)
    form = QuizForm(obj=quiz)
    
    # Get all subjects for initial load
    subjects = Subject.query.all()
    form.subject_id.choices = [(s.id, s.name) for s in subjects]
    
    # Get chapters for the selected subject
    chapters = Chapter.query.filter_by(subject_id=quiz.subject_id).all()
    form.chapter_id.choices = [(c.id, c.name) for c in chapters]
    
    if form.validate_on_submit():
        try:
            # Update quiz details
            quiz.title = form.title.data
            quiz.description = form.description.data
            quiz.subject_id = form.subject_id.data
            quiz.chapter_id = form.chapter_id.data
            quiz.start_time = form.start_time.data
            quiz.duration_minutes = form.duration.data
            
            # Delete existing questions
            Question.query.filter_by(quiz_id=quiz.id).delete()
            
            # Process questions and options from the form data
            questions_data = request.form.to_dict(flat=False)
            question_count = len([k for k in questions_data.keys() if k.startswith('questions[') and k.endswith('[text]')])

            for i in range(question_count):
                question_text = questions_data.get(f'questions[{i}][text]')[0]
                options = []
                # Get all options for this question
                option_keys = [k for k in questions_data.keys() if k.startswith(f'questions[{i}][options]')]
                option_keys.sort()  # Ensure options are in order
                for key in option_keys:
                    options.append(questions_data[key][0])
                
                if len(options) < 4:
                    flash('Each question must have exactly 4 options.', 'danger')
                    return render_template('admin/edit_quiz.html', form=form, quiz=quiz)

                correct_option = int(questions_data.get(f'questions[{i}][correct_option]')[0])

                # Create question
                question = Question(
                    quiz_id=quiz.id,
                    text=question_text,
                    options=options,
                    correct_option=correct_option
                )
                db.session.add(question)

            db.session.commit()
            flash('Quiz updated successfully!', 'success')
            return redirect(url_for('admin.list_quizzes'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating quiz: {str(e)}', 'danger')
            print(f"Error: {str(e)}")  # For debugging
    
    return render_template('admin/edit_quiz.html', form=form, quiz=quiz)