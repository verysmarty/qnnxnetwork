# Qnnex Platform - Complete Setup Guide

## Prerequisites

- Python 3.11+
- PostgreSQL database
- pip (Python package manager)

## Quick Setup

### 1. Extract the Project

```bash
tar -xzf qnnex-project-complete.tar.gz
cd qnnex-project
```

### 2. Install Python Dependencies

```bash
pip install flask flask-sqlalchemy flask-migrate flask-cors flask-jwt-extended flask-login
pip install gunicorn psycopg2-binary python-dotenv markdown markupsafe weasyprint
pip install sqlalchemy email-validator werkzeug jinja2 numpy
```

Or use the pyproject.toml:
```bash
pip install -e .
```

### 3. Set Environment Variables

Create a `.env` file or set these environment variables:

```bash
DATABASE_URL=postgresql://user:password@host:5432/dbname
SESSION_SECRET=your-secret-key-here
JWT_SECRET_KEY=your-jwt-secret
```

### 4. Initialize the Database

The database tables are created automatically when the app starts via `db.create_all()` in `app.py`.

### 5. Run the Application

```bash
# Development
python main.py

# Production
gunicorn --bind 0.0.0.0:5000 --reuse-port --reload main:app
```

The app will be available at `http://localhost:5000`

## Project Structure

```
qnnex-project/
├── app.py                    # Main Flask application with all routes
├── main.py                   # Entry point
├── models.py                 # Database models
├── pyproject.toml            # Python dependencies
├── replit.md                 # Project documentation
│
├── agriverse/                # Agriverse agricultural platform module
│   ├── api/                  # API routes for agriculture features
│   ├── core/                 # Auth, error handling
│   ├── imagery/              # Satellite image processing
│   ├── models/               # Data models (farms, crops, imagery)
│   ├── qnnex_integration/    # Qnnex protocol integration
│   └── utils/                # File upload utilities
│
├── beckn/                    # Beckn/Qnnex protocol implementation
│   ├── bap/                  # Buyer Application Platform
│   ├── bpp/                  # Buyer Provider Platform  
│   ├── qap/                  # Qnnex Application Platform
│   ├── qpp/                  # Qnnex Provider Platform
│   ├── registry/             # Network registry
│   └── common/               # Shared schemas and auth
│
├── documentation/            # Markdown documentation files
│   └── technical/            # Technical docs (architecture, API specs)
│
├── templates/                # Jinja2 HTML templates
│   ├── layout.html           # Base layout template
│   ├── index.html            # Homepage
│   ├── documentation.html    # Documentation hub
│   ├── docs/                 # SDK and example documentation
│   │   ├── sdk/              # SDK guides (JS, Python, Java, PHP, Go)
│   │   └── examples/         # Domain examples (9 examples)
│   ├── documentation/        # Technical documentation pages
│   │   ├── home.html
│   │   └── integration/      # Integration docs (Agriverse, etc.)
│   ├── business_digitization/ # Business module templates
│   ├── urban_cleantech/      # Urban & cleantech templates
│   └── ... (50+ template files)
│
├── static/                   # Static assets
│   ├── css/                  # Stylesheets
│   └── js/                   # JavaScript files
│
└── utils/                    # Utility modules
    └── route_debugger.py     # Route debugging tool
```

## Key Pages & Routes

| Route | Description |
|-------|-------------|
| `/` | Homepage |
| `/docs` | Documentation hub |
| `/docs/sdk/javascript` | JavaScript SDK guide |
| `/docs/sdk/python` | Python SDK guide |
| `/docs/sdk/java` | Java SDK guide |
| `/docs/sdk/php` | PHP SDK guide |
| `/docs/sdk/go` | Go SDK guide |
| `/docs/examples` | Examples gallery |
| `/docs/architects` | Architecture documentation |
| `/docs/developers` | Developer documentation |
| `/docs/operations` | Operations documentation |
| `/architecture-costs` | Interactive cost modeling tool |
| `/architecture-costs/download-pdf` | Download cost estimate PDF |
| `/docs/integration/agriverse` | Agriverse integration docs |
| `/agriverse-caas` | Agriverse CaaS platform |
| `/business-digitization` | Business digitization module |
| `/health` | Health check endpoint |

## Notes for Claude Code

1. The app uses Flask with Jinja2 templates (server-side rendering)
2. Bootstrap 5 is loaded via CDN in the layout template
3. The database connection is optional - the app has graceful degradation
4. WeasyPrint is used for PDF generation (may need system dependencies)
5. All routes are defined in `app.py` (monolithic route file ~3500 lines)
6. The `beckn/` directory contains the protocol implementation rebrand from ONDC to Qnnex
