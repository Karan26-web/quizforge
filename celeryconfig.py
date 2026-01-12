from celery.schedules import crontab

# Broker and Backend settings
broker_url = 'redis://redis:6379/0'
result_backend = 'redis://redis:6379/0'

# Timezone
timezone = 'UTC'

# Task settings
task_serializer = 'json'
result_serializer = 'json'
accept_content = ['json']

# Schedule settings
beat_schedule = {
    'cleanup-expired-tokens': {
        'task': 'tasks.cleanup_expired_tokens',
        'schedule': crontab(hour='*/1'),  # Run every hour
    },
    'calculate-user-statistics': {
        'task': 'tasks.calculate_user_statistics',
        'schedule': crontab(minute='*/30'),  # Run every 30 minutes
    },
    'send-daily-reminders': {
        'task': 'tasks.send_quiz_reminders',
        'schedule': crontab(hour=9, minute=0),  # Run daily at 9 AM
    }
}

# Task routes
task_routes = {
    'tasks.send_quiz_results_task': {'queue': 'email'},
    'tasks.cleanup_expired_tokens': {'queue': 'maintenance'},
    'tasks.calculate_user_statistics': {'queue': 'stats'}
} 