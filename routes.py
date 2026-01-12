from flask import Blueprint, render_template, redirect, url_for, flash, request, session
from flask_login import login_user, logout_user, login_required, current_user
from extensions import db, login_manager
from models import User
from forms import RegisterForm, LoginForm
from datetime import date, datetime
from werkzeug.security import check_password_hash


bp = Blueprint('main', __name__)


@login_manager.user_loader
def load_user(user_id):
    """Load user from database by ID"""
    try:
        return User.query.get(int(user_id))
    except Exception as e:
        print(f"Error loading user {user_id}: {str(e)}")
        return None


@login_manager.unauthorized_handler
def unauthorized():
    """Handle unauthorized access"""
    flash('Please log in to access this page.', 'info')
    return redirect(url_for('main.login'))


@bp.route('/')
def home():
    """Landing page - shows landing if not authenticated, redirects to dashboard if authenticated"""
    try:
        print(f"Home route accessed. Authenticated: {current_user.is_authenticated}")
        
        if current_user.is_authenticated:
            print(f"User authenticated: {current_user.email}, Role: {current_user.role}")
            if current_user.is_admin():
                print("Redirecting to admin dashboard")
                return redirect(url_for('admin.dashboard'))
            else:
                print("Redirecting to student dashboard")
                return redirect(url_for('student.dashboard'))
        
        # Not authenticated - show landing page
        print("User not authenticated, showing landing page")
        return render_template('landing.html', form=LoginForm())
        
    except Exception as e:
        print(f"Error in home route: {str(e)}")
        print(f"Exception type: {type(e).__name__}")
        # Don't redirect to login on error - show landing page instead
        return render_template('landing.html', form=LoginForm())


@bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        if current_user.is_admin():
            return redirect(url_for('admin.dashboard'))
        return redirect(url_for('student.dashboard'))

    form = RegisterForm()
    if form.validate_on_submit():
        try:
            # Check if user already exists
            if User.query.filter_by(email=form.email.data).first():
                flash('Email already registered. Please use a different email.', 'danger')
                return render_template('register.html', form=form)
            
            if User.query.filter_by(username=form.username.data).first():
                flash('Username already taken. Please choose a different one.', 'danger')
                return render_template('register.html', form=form)

            # Create new user
            user = User(
                username=form.username.data,
                email=form.email.data,
                full_name=form.full_name.data,
                role='student',  # Default role for registration
                dob=form.dob.data,
                qualification=form.qualification.data
            )
            user.set_password(form.password.data)
            
            db.session.add(user)
            db.session.commit()
            
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('main.login'))
            
        except Exception as e:
            db.session.rollback()
            flash('An error occurred during registration. Please try again.', 'danger')
            print(f"Registration error: {str(e)}")
    
    return render_template('register.html', form=form)


@bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        if current_user.is_admin():
            return redirect(url_for('admin.dashboard'))
        return redirect(url_for('student.dashboard'))

    form = LoginForm()
    if form.validate_on_submit():
        try:
            user = User.query.filter_by(email=form.email.data).first()
            
            if user and user.check_password(form.password.data):
                session.permanent = True  # Make the session permanent
                login_user(user, remember=True)  # Enable remember me
                flash(f'Welcome {user.full_name}!', 'success')
                
                # Debug prints
                print(f"Login successful for user: {user.email}")
                print(f"User role: {user.role}")
                print(f"Is admin: {user.is_admin()}")
                print(f"Redirecting to: {'admin.dashboard' if user.is_admin() else 'student.dashboard'}")
                
                if user.is_admin():
                    return redirect(url_for('admin.dashboard'))
                else:
                    return redirect(url_for('student.dashboard'))
            else:
                flash('Invalid email or password', 'danger')
                print(f"Login failed for email: {form.email.data}")
        except Exception as e:
            flash('An error occurred during login. Please try again.', 'danger')
            print(f"Login error: {str(e)}")
            print(f"Exception type: {type(e).__name__}")
    elif form.errors:
        print(f"Form validation errors: {form.errors}")
        for field, errors in form.errors.items():
            for error in errors:
                flash(f"{field}: {error}", 'danger')
    
    return render_template('login.html', form=form)


@bp.route('/logout')
@login_required
def logout():
    # First clear the session
    session.clear()
    # Then logout the user
    logout_user()
    flash('You have been logged out successfully.', 'success')
    # Force a clean redirect to login
    return redirect(url_for('main.login', _external=True))