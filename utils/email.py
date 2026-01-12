from flask_mail import Message
from flask import current_app, render_template_string
from extensions import mail

def send_verification_email(user):
    token = user.generate_verification_token()
    verification_url = f"{current_app.config['BASE_URL']}/verify/{token}"
    
    email_template = """
    <h2>Welcome to Quiz Master!</h2>
    <p>Dear {{ user.full_name }},</p>
    <p>Thank you for registering. Please verify your email by clicking the link below:</p>
    <p><a href="{{ verification_url }}">Verify Email</a></p>
    <p>This link will expire in 24 hours.</p>
    <p>If you did not register for Quiz Master, please ignore this email.</p>
    """
    
    msg = Message(
        'Verify your Quiz Master account',
        sender=current_app.config['MAIL_DEFAULT_SENDER'],
        recipients=[user.email]
    )
    
    msg.html = render_template_string(
        email_template,
        user=user,
        verification_url=verification_url
    )
    
    try:
        mail.send(msg)
        return True
    except Exception as e:
        current_app.logger.error(f"Error sending verification email: {str(e)}")
        return False

def send_quiz_results(user, quiz_attempt):
    msg = Message(
        f'Your Quiz Results: {quiz_attempt.quiz.title}',
        sender=current_app.config['MAIL_DEFAULT_SENDER'],
        recipients=[user.email]
    )
    
    email_template = """
    <h2>Quiz Results</h2>
    <p>Dear {{ user.full_name }},</p>
    <p>Here are your results for {{ quiz.title }}:</p>
    <ul>
        <li>Score: {{ attempt.score }}%</li>
        <li>Completed: {{ attempt.completed_at.strftime('%Y-%m-%d %H:%M') }}</li>
        <li>Status: {{ "Pass" if attempt.score >= 40 else "Fail" }}</li>
    </ul>
    <p>Keep up the good work!</p>
    """
    
    msg.html = render_template_string(
        email_template,
        user=user,
        quiz=quiz_attempt.quiz,
        attempt=quiz_attempt
    )
    
    try:
        mail.send(msg)
        return True
    except Exception as e:
        current_app.logger.error(f"Error sending quiz results email: {str(e)}")
        return False 