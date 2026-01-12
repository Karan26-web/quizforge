from flask import Blueprint, jsonify

api_docs_bp = Blueprint('api_docs', __name__)

@api_docs_bp.route('/api/docs')
def api_documentation():
    """Return API documentation in JSON format"""
    return jsonify({
        'api_version': '1.0',
        'endpoints': {
            'authentication': {
                'login': {
                    'url': '/login',
                    'method': 'POST',
                    'description': 'Authenticate user and create session',
                    'parameters': ['email', 'password']
                },
                'register': {
                    'url': '/register',
                    'method': 'POST',
                    'description': 'Register new user account',
                    'parameters': ['username', 'email', 'password', 'full_name', 'qualification', 'dob']
                },
                'verify_email': {
                    'url': '/verify/<token>',
                    'method': 'GET',
                    'description': 'Verify user email address'
                }
            },
            'quizzes': {
                'list': {
                    'url': '/student/quizzes',
                    'method': 'GET',
                    'description': 'List available quizzes'
                },
                'take': {
                    'url': '/student/quiz/<quiz_id>/start',
                    'method': 'POST',
                    'description': 'Start a quiz attempt'
                },
                'submit': {
                    'url': '/student/quiz/attempt/<attempt_id>/submit',
                    'method': 'POST',
                    'description': 'Submit quiz answers'
                }
            },
            'admin': {
                'create_quiz': {
                    'url': '/admin/create-quiz',
                    'method': 'POST',
                    'description': 'Create new quiz',
                    'parameters': ['title', 'description', 'subject_id', 'chapter_id', 'start_time', 'duration']
                },
                'manage_subjects': {
                    'url': '/admin/subjects',
                    'method': 'GET/POST',
                    'description': 'Manage subjects and chapters'
                }
            },
            'progress': {
                'view': {
                    'url': '/student/progress',
                    'method': 'GET',
                    'description': 'View student progress'
                },
                'leaderboard': {
                    'url': '/student/leaderboard',
                    'method': 'GET',
                    'description': 'View student leaderboard'
                }
            }
        },
        'models': {
            'User': {
                'fields': ['id', 'username', 'email', 'full_name', 'role', 'qualification', 'dob'],
                'relationships': ['quiz_attempts', 'progress_records']
            },
            'Quiz': {
                'fields': ['id', 'title', 'description', 'subject_id', 'chapter_id', 'start_time', 'duration_minutes'],
                'relationships': ['questions', 'attempts']
            },
            'Question': {
                'fields': ['id', 'quiz_id', 'question_text', 'options', 'correct_option'],
                'relationships': ['quiz', 'user_answers']
            }
        }
    }) 