# Nexus Enterprise Resource Planning (ERP) System

A comprehensive, production-grade ERP system built with Django 5.1+ and Django REST Framework, featuring modules for financial management, human resources, supply chain, manufacturing, quality control, customer relationship management, and fleet management.

## Features

- **Financial Management**: General ledger, accounts payable/receivable, budgeting, multi-currency support
- **Human Resources**: Employee management, payroll, attendance, performance reviews, training
- **Supply Chain**: Inventory management, procurement, vendor management, warehouse operations
- **Manufacturing**: Production planning, bill of materials, work orders, quality assurance
- **Quality Control**: Inspection plans, non-conformance tracking, CAPA, document control
- **CRM**: Customer management, sales orders, support tickets, marketing campaigns
- **Fleet Management**: Vehicle tracking, maintenance scheduling, incident reporting
- **Project Management**: Task tracking, resource allocation, milestone management
- **Reporting & Analytics**: Real-time dashboards, custom reports, data export

## Requirements

- Python 3.12+
- Django 5.1+
- PostgreSQL 13+ (optional, SQLite supported for development)
- Redis 6+ (optional, for caching and background tasks)

## Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd ERP_1
```

### 2. Create Virtual Environment

```bash
python -m venv venv
# On Windows:
venv\Scripts\activate
# On Unix/MacOS:
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Environment Configuration

Copy the example environment file and configure it:

```bash
copy .env.example .env
```

Edit `.env` with your settings:
- Set `DEBUG=False` for production
- Generate a secure `SECRET_KEY`
- Configure database settings (PostgreSQL recommended for production)
- Set up Redis URL if using caching/background tasks

### 5. Database Setup

```bash
# Run migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Load initial data (optional)
python manage.py loaddata initial_data
```

## Running the Application

### Development Server

```bash
python manage.py runserver
```

The application will be available at `http://127.0.0.1:8000`

### Production Deployment

#### Using Docker

```bash
# Build Docker image
docker build -t nexus-erp .

# Run with Docker Compose
docker-compose up -d
```

#### Manual Deployment

```bash
# Collect static files
python manage.py collectstatic

# Run with Gunicorn
gunicorn nexus_erp.wsgi:application --bind 0.0.0.0:8000
```

## Project Structure

```
ERP_1/
├── apps/                    # Django applications
│   ├── financial_management/
│   ├── human_resources/
│   ├── supply_chain/
│   ├── manufacturing/
│   ├── quality_control/
│   ├── crm/
│   ├── fleet_management/
│   └── project_management/
├── nexus_erp/              # Main project configuration
├── templates/              # HTML templates
├── static/                 # Static assets
├── tests/                  # Test suite
├── scripts/                # Utility scripts
├── documentation/          # Additional documentation
├── manage.py              # Django management script
├── requirements.txt       # Python dependencies
├── Dockerfile             # Docker configuration
├── docker-compose.yml     # Docker Compose configuration
└── README.md             # This file
```

## Testing

```bash
# Run all tests
pytest

# Run specific app tests
pytest apps/financial_management/

# Run with coverage
pytest --cov=apps --cov-report=html
```

## API Documentation

The REST API is available at `/api/` when running the server. API documentation can be accessed via Django REST Framework's built-in browsable API at `/api/docs/`.

## Maintenance

### Database Backups

```bash
# SQLite backup
copy nexus_erp.sqlite3 backup\nexus_erp_backup.sqlite3

# PostgreSQL backup
pg_dump nexus_erp_db > backup/nexus_erp_backup.sql
```

### Log Management

Application logs are stored in the `logs/` directory. Configure log rotation in `nexus_erp/settings.py`.

### Performance Monitoring

Monitor application performance using Django Debug Toolbar in development or configure production monitoring tools like Sentry or New Relic.

## Security

- Ensure `DEBUG=False` in production
- Use strong, unique `SECRET_KEY`
- Configure `ALLOWED_HOSTS` properly
- Enable HTTPS with valid SSL certificates
- Regular security updates: `pip install --upgrade -r requirements.txt`
- Review `.env.example` for security best practices

## Troubleshooting

### Common Issues

**Migration Errors:**
```bash
python manage.py migrate --fake-initial
```

**Static Files Not Loading:**
```bash
python manage.py collectstatic --noinput
```

**Database Connection Issues:**
- Verify database credentials in `.env`
- Ensure database server is running
- Check firewall settings

## Support

For technical support, contact the development team or refer to the documentation in the `documentation/` directory.

## License

Proprietary License - All Rights Reserved
Copyright (c) 2026 Nexus Enterprise Global Corp.

## Version History

- v1.0.0 - Initial release with core ERP modules
- Regular updates and improvements tracked in git commit history