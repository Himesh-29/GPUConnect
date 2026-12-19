#!/usr/bin/env bash
# exit on error
set -o errexit

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# Create custom migrations directory if it doesn't exist
mkdir -p custom_migrations/sites
touch custom_migrations/__init__.py
touch custom_migrations/sites/__init__.py

# Collect static files
python manage.py collectstatic --no-input

# Run migrations
python manage.py migrate

# Create superuser from env vars if not already configured
if [ -n "$DJANGO_SUPERUSER_USERNAME" ] && [ -n "$DJANGO_SUPERUSER_PASSWORD" ]; then
  python manage.py shell -c "
import os
from django.contrib.auth import get_user_model
User = get_user_model()
username = os.environ['DJANGO_SUPERUSER_USERNAME']
email = os.environ.get('DJANGO_SUPERUSER_EMAIL', '')
password = os.environ['DJANGO_SUPERUSER_PASSWORD']
user, created = User.objects.get_or_create(username=username, defaults={'email': email})
if created or not user.is_superuser:
    user.is_staff = True
    user.is_superuser = True
    if email and not user.email:
        user.email = email
    user.set_password(password)
    user.save()
    print(f'Superuser configured: {username}')
else:
    print(f'Superuser already exists: {username}')
"
fi

# Configure the Sites framework (required for django-allauth)
python manage.py shell -c "
from django.contrib.sites.models import Site
import os
domain = os.environ.get('RENDER_EXTERNAL_HOSTNAME', 'localhost')
Site.objects.update_or_create(id=1, defaults={'domain': domain, 'name': 'GPU Connect'})
print(f'Site configured: {domain}')
"
