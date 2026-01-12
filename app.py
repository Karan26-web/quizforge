from flask import Flask, session
from configuration import Config
from extensions import db, login_manager, migrate, session as flask_session, csrf
from datetime import timedelta
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Set session lifetime
    app.permanent_session_lifetime = timedelta(minutes=30)
    app.config['SESSION_TYPE'] = 'filesystem'
    app.config['SESSION_PERMANENT'] = True

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    flask_session.init_app(app)  # Initialize Flask-Session
    csrf.init_app(app)  # Initialize CSRF protection

    # Initialize login manager
    login_manager.init_app(app)
    login_manager.login_view = 'main.login'
    login_manager.login_message_category = 'info'
    login_manager.session_protection = 'strong'

    with app.app_context():
        # Import models
        from models import User

        @login_manager.user_loader
        def load_user(user_id):
            try:
                return User.query.get(int(user_id))
            except Exception as e:
                logger.error(f"Error loading user: {str(e)}")
                return None

        # Import and register blueprints
        try:
            from routes import bp as main_bp
            from admin_routes import admin_bp
            from student_routes import student_bp

            app.register_blueprint(main_bp)
            app.register_blueprint(admin_bp, url_prefix='/admin')
            app.register_blueprint(student_bp, url_prefix='/student')
        except Exception as e:
            logger.error(f"Error registering blueprints: {str(e)}")
            raise

    return app

app = create_app()

if __name__ == '__main__':
    app.run(debug=True)

