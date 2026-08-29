---
title: "Deployment"
created: 2026-08-29
updated: 2026-08-29
tags: [deployment, docker, production]
---

# Deployment

## When to Use
- Deploying to production
- Setting up Docker
- Configuring environment variables
- Troubleshooting deployment issues

## Docker Setup

### Dockerfile
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["gunicorn", "youtube_notifier.wsgi:application", "--bind", "0.0.0.0:8000"]
```

### docker-compose.yml
```yaml
version: '3.8'
services:
  web:
    build: .
    ports:
      - "8000:8000"
    environment:
      - POSTGRES_DB=youtube_notifier
      - POSTGRES_USER=user
      - POSTGRES_PASSWORD=pass
    depends_on:
      - db
  db:
    image: postgres:15
    environment:
      - POSTGRES_DB=youtube_notifier
      - POSTGRES_USER=user
      - POSTGRES_PASSWORD=pass
```

## Environment Variables
```bash
# Required
POSTGRES_DB=youtube_notifier
POSTGRES_USER=user
POSTGRES_PASSWORD=pass

# Optional
DJANGO_SECRET_KEY=your-secret-key
DJANGO_DEBUG=False
```

## Production Checklist
- [ ] Set `DEBUG=False`
- [ ] Configure `ALLOWED_HOSTS`
- [ ] Set `SECRET_KEY` from environment
- [ ] Configure database (PostgreSQL recommended)
- [ ] Set up static files: `python manage.py collectstatic`
- [ ] Create superuser: `python manage.py createsuperuser`
- [ ] Load initial data: `python manage.py loaddata fixture.json`

## Commands
```bash
# Build and run
docker-compose up -d

# View logs
docker-compose logs -f web

# Run migrations
docker-compose exec web python manage.py migrate

# Create superuser
docker-compose exec web python manage.py createsuperuser
```

## Troubleshooting
- Check logs: `docker-compose logs web`
- Enter container: `docker-compose exec web bash`
- Check database: `docker-compose exec web python manage.py dbshell`
