FROM python:3.11-slim

# Install system dependencies needed for weasyprint, cairosvg, and psycopg2
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    libpq-dev \
    libcairo2 \
    libpango-1.0-0 \
    libpangocairo-1.0-0 \
    libgdk-pixbuf2.0-0 \
    libffi-dev \
    shared-mime-info \
    fonts-liberation \
    fonts-dejavu-core \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements first for Docker layer caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the entire project
COPY . .

# Create stub modules for missing integrations so app starts cleanly
RUN python -c "
import os

# health_tech_api stub
stub = '''from flask import Blueprint
health_tech_bp = Blueprint(\"health_tech\", __name__, url_prefix=\"/health-tech-api\")
'''
with open('health_tech_api.py', 'w') as f:
    f.write(stub)

# integrations package stubs
os.makedirs('integrations/iot', exist_ok=True)
os.makedirs('integrations/energy', exist_ok=True)
os.makedirs('integrations/blockchain', exist_ok=True)

for path in ['integrations/__init__.py', 'integrations/iot/__init__.py',
             'integrations/energy/__init__.py', 'integrations/blockchain/__init__.py']:
    open(path, 'a').close()

iot_stub = '''from flask import Blueprint
iot_bp = Blueprint(\"iot\", __name__, url_prefix=\"/iot\")
'''
energy_stub = '''from flask import Blueprint
energy_bp = Blueprint(\"energy\", __name__, url_prefix=\"/energy\")
'''
blockchain_stub = '''from flask import Blueprint
token_bp = Blueprint(\"token\", __name__, url_prefix=\"/token\")
contract_bp = Blueprint(\"contract\", __name__, url_prefix=\"/contract\")
'''

with open('integrations/iot/api.py', 'w') as f: f.write(iot_stub)
with open('integrations/energy/api.py', 'w') as f: f.write(energy_stub)
with open('integrations/blockchain/api.py', 'w') as f: f.write(blockchain_stub)
print('Stub modules created successfully')
"

# Expose the port Render will use
EXPOSE 5000

# Start with gunicorn
CMD gunicorn --bind 0.0.0.0:$PORT --workers 2 --timeout 120 main:app
