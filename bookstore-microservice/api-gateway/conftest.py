import os
import sys

# Ensure the api-gateway project root is on sys.path
sys.path.insert(0, os.path.dirname(__file__))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "service.settings")

import django
django.setup()
