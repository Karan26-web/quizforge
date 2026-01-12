from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, DateField, TextAreaField, SelectField, DateTimeLocalField, IntegerField
from wtforms.validators import DataRequired, Email, EqualTo, Length, NumberRange
from datetime import datetime

class RegisterForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=50)])
    full_name = StringField('Full Name', validators=[DataRequired(), Length(max=50)])
    email = StringField('Email', validators=[DataRequired(), Email(), Length(max=50)])
    qualification = StringField('Qualification', validators=[DataRequired(), Length(max=100)])
    dob = DateField('Date of Birth', validators=[DataRequired()], format='%Y-%m-%d')
    password = PasswordField('Password', validators=[DataRequired(), Length(min=8)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Register')

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')

class QuizForm(FlaskForm):
    title = StringField('Quiz Title', validators=[DataRequired(), Length(min=3, max=100)])
    description = TextAreaField('Description', validators=[DataRequired()])
    subject_id = SelectField('Subject', coerce=int, validators=[DataRequired()], default=0)
    chapter_id = SelectField('Chapter', coerce=int, validators=[DataRequired()], default=0)
    start_time = DateTimeLocalField(
        'Start Time',
        format='%Y-%m-%dT%H:%M',
        validators=[DataRequired()],
        default=lambda: datetime.now()
    )
    duration = IntegerField('Duration (minutes)', validators=[DataRequired(), NumberRange(min=1, max=180)])
    submit = SubmitField('Create Quiz')

    def __init__(self, *args, **kwargs):
        super(QuizForm, self).__init__(*args, **kwargs)
        from models import Subject
        # Populate subject choices
        subjects = Subject.query.all()
        self.subject_id.choices = [(s.id, s.name) for s in subjects]
        # Initialize chapter choices with a default option
        self.chapter_id.choices = [(0, 'Select Subject First')]