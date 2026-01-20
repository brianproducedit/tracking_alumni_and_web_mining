# Alumni Tracking System - Backend

FastAPI-based backend service for the Alumni Tracking System, providing REST API endpoints for alumni management, web mining, analytics, and user authentication.

## 🚀 Features

- **REST API**: Complete RESTful API with automatic OpenAPI documentation
- **Web Mining**: Ethical data collection from public sources
- **Authentication**: JWT-based authentication with role-based access control
- **Database**: PostgreSQL with SQLAlchemy ORM and Alembic migrations
- **Background Tasks**: Celery integration for asynchronous processing
- **Audit Logging**: Comprehensive logging of all system activities

## 📋 Prerequisites

- **Python 3.12+**
- **PostgreSQL 13+**
- **Redis** (for background tasks)
- **Git**

## 🛠️ Installation

### 1. Clone and Setup
```bash
git clone https://github.com/yourusername/tracking_alumni_and_web_mining.git
cd tracking_alumni_and_web_mining/backend
```

### 2. Create Virtual Environment
```bash
python -m venv venv
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Environment Configuration

Copy the example environment file:
```bash
cp .env.example .env
```

Edit `.env` with your configuration:
```env
# Database
DATABASE_URL=postgresql://username:password@localhost:5432/alumni_tracking

# Security
SECRET_KEY=your-super-secret-key-here-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Redis (for background tasks)
REDIS_URL=redis://localhost:6379

# Email (optional)
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password
MAIL_FROM=your-email@gmail.com
MAIL_PORT=587
MAIL_SERVER=smtp.gmail.com

# Debug
DEBUG_REQUEST_LOGS=true
DEBUG_STARTUP_ROUTE_DUMP=true
```

### 5. Database Setup

#### Option A: Using PostgreSQL
```bash
# Install PostgreSQL and create database
createdb alumni_tracking

# Run migrations
alembic upgrade head

# Create admin user
python scripts/create_admin_user.py
```

#### Option B: Using SQLite (Development Only)
```env
DATABASE_URL=sqlite:///./alumni_tracking.db
```

```bash
# Run migrations
alembic upgrade head

# Create admin user
python scripts/create_admin_user.py
```

## 🚀 Running the Application

### Development Mode
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Production Mode
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

### With Gunicorn (Production)
```bash
pip install gunicorn
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

## 📚 API Documentation

Once running, access:
- **API Documentation**: http://localhost:8000/docs
- **Alternative Docs**: http://localhost:8000/redoc
- **OpenAPI Schema**: http://localhost:8000/openapi.json

## 🔧 Available Scripts

### Database Management
```bash
# Create new migration
alembic revision --autogenerate -m "migration message"

# Run migrations
alembic upgrade head

# Rollback migration
alembic downgrade -1

# Show current revision
alembic current
```

### User Management
```bash
# Create admin user
python scripts/create_admin_user.py

# Create super admin
python scripts/create_super_admin.py
```

### Database Inspection
```bash
# Inspect database schema
python scripts/inspect_db.py
```

## 🏗️ Project Structure

```
backend/
├── alembic/                 # Database migrations
├── app/
│   ├── api/                 # API route handlers
│   │   ├── alumni.py        # Alumni management endpoints
│   │   ├── auth.py          # Authentication endpoints
│   │   ├── web_mining.py    # Web mining operations
│   │   └── ...
│   ├── core/                # Core functionality
│   │   ├── auth.py          # Authentication logic
│   │   ├── config.py        # Application configuration
│   │   ├── database.py      # Database connection
│   │   └── security.py      # Security utilities
│   ├── models/              # SQLAlchemy models
│   │   ├── models.py        # Database models
│   │   └── schemas.py       # Pydantic schemas
│   ├── services/            # Business logic
│   │   ├── alumni_service.py
│   │   ├── web_mining_service.py
│   │   └── ...
│   └── middleware/          # Custom middleware
├── scripts/                 # Utility scripts
├── requirements.txt         # Python dependencies
├── main.py                  # Application entry point
└── alembic.ini             # Alembic configuration
```

## 🔐 Authentication

The system uses JWT tokens for authentication. Default admin credentials:

- **Username**: admin@university.edu
- **Password**: admin123

### User Roles
- **SUPER_ADMIN**: Full system access, user management
- **ADMIN**: Administrative functions, mining operations
- **STAFF**: Alumni data management
- **ALUMNUS**: Self-service access

## 🌐 Web Mining

### Supported Sources
- Google Scholar
- LinkedIn
- ResearchGate
- University Directories
- Company Websites

### Configuration
Mining behavior is configured in `app/core/web_mining_config.py`:
- Rate limits per source
- Daily request limits
- Timeout settings
- Privacy compliance settings

## 🧪 Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_auth.py
```

## 🔍 Monitoring & Debugging

### Debug Mode
Set in `.env`:
```env
DEBUG_REQUEST_LOGS=true
DEBUG_STARTUP_ROUTE_DUMP=true
```

### Health Checks
- **Health Endpoint**: GET `/health`
- **Ping Endpoint**: GET `/debug/ping`

### Logs
Application logs are output to stdout/stderr. Configure your deployment platform for log aggregation.

## 🚀 Deployment

### Docker (Recommended)
```dockerfile
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Environment Variables for Production
```env
DATABASE_URL=postgresql://user:pass@host:5432/db
SECRET_KEY=your-production-secret-key
DEBUG_REQUEST_LOGS=false
DEBUG_STARTUP_ROUTE_DUMP=false
```

## 🐛 Troubleshooting

### Common Issues

**Database Connection Failed**
- Verify PostgreSQL is running
- Check DATABASE_URL in .env
- Ensure database exists: `createdb alumni_tracking`

**Import Errors**
- Ensure virtual environment is activated
- Reinstall dependencies: `pip install -r requirements.txt`

**Permission Denied**
- Check file permissions
- Ensure user has database access

**Web Mining Not Working**
- Check internet connectivity
- Verify proxy settings if behind corporate firewall
- Review web_mining_config.py settings

## 📞 Support

- Check API documentation at `/docs`
- Review application logs
- Create GitHub issues for bugs/features</content>
<parameter name="filePath">c:\Users\k.off\Documents\Programming\Programming Projects\Python\Tracking Alumni Using Web Mining\Tracking Alumni + mobileApp + gps tracker\alumni-tracking-system\backend\README.md