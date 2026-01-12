from extensions import celery, db
from models import User, UserQuiz
from utils.email import send_quiz_results
from flask import current_app

@celery.task
def send_quiz_results_task(user_id, quiz_attempt_id):
    """Send quiz results email asynchronously"""
    with current_app.app_context():
        user = User.query.get(user_id)
        quiz_attempt = UserQuiz.query.get(quiz_attempt_id)
        
        if user and quiz_attempt:
            send_quiz_results(user, quiz_attempt)

@celery.task
def cleanup_expired_tokens():
    """Clean up expired verification tokens"""
    from datetime import datetime, timedelta
    with current_app.app_context():
        expiry_time = datetime.utcnow() - timedelta(hours=24)
        expired_users = User.query.filter(
            User.token_generated_at <= expiry_time,
            User.email_verified == False
        ).all()
        
        for user in expired_users:
            user.verification_token = None
            user.token_generated_at = None
        
        db.session.commit()

@celery.task
def calculate_user_statistics():
    """Update user statistics periodically"""
    with current_app.app_context():
        users = User.query.filter_by(role='student').all()
        for user in users:
            attempts = UserQuiz.query.filter_by(student_id=user.id).all()
            total_score = sum(attempt.score or 0 for attempt in attempts)
            avg_score = total_score / len(attempts) if attempts else 0
            
            # Update user progress records
            for progress in user.progress_records:
                progress.average_score = avg_score
                progress.total_quizzes_completed = len([a for a in attempts if a.status == 'completed'])
                progress.last_updated = datetime.utcnow()
        
        db.session.commit() 