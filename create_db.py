from flask import Flask
from configuration import Config
from extensions import db
from datetime import datetime
import logging

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    
    # Initialize extensions
    db.init_app(app)
    
    return app

def init_db():
    try:
        app = create_app()
        with app.app_context():
            print("Creating tables...")
            # Import models here to avoid circular imports
            from models import User, Subject, Chapter, Quiz, Question, UserQuiz, UserAnswer, UserProgress
            
            # Drop all tables first
            db.drop_all()
            
            # Create all tables
            db.create_all()
            
            # Check if admin user exists
            admin = User.query.filter_by(username='admin').first()
            if not admin:
                print("Creating admin user...")
                admin = User(
                    username='admin',
                    email='admin@example.com',
                    full_name='Admin User',
                    role='admin',
                    qualification='Administrator',
                    dob=datetime(1990, 1, 1).date(),
                    created_at=datetime.utcnow()
                )
                admin.set_password('admin123')
                db.session.add(admin)
                db.session.commit()
                print("Admin user created successfully!")
            
            # Verify tables
            print("\nVerifying database tables:")
            for table in db.metadata.tables:
                print(f"- {table}")
            
            print("\nDatabase initialization completed successfully!")
            
    except Exception as e:
        print(f"Error initializing database: {str(e)}")
        if 'db' in locals():
            db.session.rollback()
        raise

if __name__ == '__main__':
    init_db()

