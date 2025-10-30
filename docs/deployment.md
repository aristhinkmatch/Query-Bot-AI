# Deployment Guide

## Prerequisites

### System Requirements
- Ubuntu 20.04+ or similar Linux distribution
- Python 3.11+
- PostgreSQL 15+ or MySQL 8+
- Docker and Docker Compose (optional)
- 4GB RAM minimum, 8GB recommended
- 10GB free disk space

### Dependencies
```bash
# System packages
sudo apt update
sudo apt install python3.12-venv postgresql postgresql-contrib

# Python packages (see requirements.txt)
pip install -r requirements.txt
```

## Local Development Setup

### 1. Clone and Setup
```bash
git clone <repository-url>
cd query-bot-ai
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Database Setup
```bash
# Create database
sudo -u postgres createdb querybot

# Set environment variables
export DATABASE_URL="postgresql://postgres:password@localhost/querybot"
export OPENAI_API_KEY="your-openai-api-key"
```

### 3. Run Migrations
```bash
alembic upgrade head
```

### 4. Seed Data (Optional)
```bash
python scripts/seed_db.py
```

### 5. Start Application
```bash
python src/main.py
```

The API will be available at `http://localhost:8000`

## Docker Deployment

### Using Docker Compose (Recommended)
```bash
# Build and start services
docker-compose up --build

# Run in background
docker-compose up -d --build
```

### Manual Docker Build
```bash
# Build image
docker build -t query-bot-ai .

# Run container
docker run -p 8000:8000 \
  -e DATABASE_URL="postgresql://host:port/db" \
  -e OPENAI_API_KEY="your-key" \
  query-bot-ai
```

## Production Deployment

### 1. Server Preparation
```bash
# Update system
sudo apt update && sudo apt upgrade

# Install required packages
sudo apt install python3.12-venv postgresql nginx certbot

# Configure firewall
sudo ufw allow 80
sudo ufw allow 443
sudo ufw allow 22
sudo ufw enable
```

### 2. Database Setup
```bash
# Create production database
sudo -u postgres createuser --createdb --pwprompt querybot_user
sudo -u postgres createdb -O querybot_user querybot_prod

# Configure PostgreSQL for production
sudo nano /etc/postgresql/15/main/postgresql.conf
# Set appropriate memory and connection limits

sudo systemctl restart postgresql
```

### 3. Application Deployment
```bash
# Create application user
sudo useradd -m -s /bin/bash querybot
sudo usermod -aG querybot www-data

# Clone repository
sudo -u querybot git clone <repository-url> /home/querybot/app
cd /home/querybot/app

# Setup virtual environment
sudo -u querybot python3 -m venv venv
sudo -u querybot ./venv/bin/pip install -r requirements.txt

# Configure environment
sudo -u querybot cp .env.example .env
sudo -u querybot nano .env  # Edit with production values
```

### 4. Process Management
```bash
# Create systemd service
sudo nano /etc/systemd/system/querybot.service
```

Add the following content:
```ini
[Unit]
Description=Agentic AI Query Platform
After=network.target

[Service]
User=querybot
Group=querybot
WorkingDirectory=/home/querybot/app
Environment="PATH=/home/querybot/app/venv/bin"
ExecStart=/home/querybot/app/venv/bin/python src/main.py
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
# Enable and start service
sudo systemctl daemon-reload
sudo systemctl enable querybot
sudo systemctl start querybot
```

### 5. Reverse Proxy Setup (Nginx)
```bash
# Install and configure Nginx
sudo apt install nginx
sudo nano /etc/nginx/sites-available/querybot
```

Add the following configuration:
```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

```bash
# Enable site
sudo ln -s /etc/nginx/sites-available/querybot /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### 6. SSL Certificate
```bash
# Get SSL certificate
sudo certbot --nginx -d your-domain.com

# Configure automatic renewal
sudo crontab -e
# Add: 0 12 * * * /usr/bin/certbot renew --quiet
```

### 7. Environment Configuration
```bash
# Create production .env file
sudo -u querybot nano /home/querybot/app/.env
```

Add production configuration:
```env
DATABASE_URL=postgresql://querybot_user:password@localhost/querybot_prod
OPENAI_API_KEY=your-production-openai-key
SECRET_KEY=your-production-secret-key
DEBUG=false
```

### 8. Monitoring Setup
```bash
# Install monitoring tools
sudo apt install prometheus-node-exporter

# Configure log rotation
sudo nano /etc/logrotate.d/querybot
```

Add log rotation configuration:
```
/home/querybot/app/logs/*.log {
    daily
    rotate 30
    compress
    delaycompress
    missingok
    create 644 querybot querybot
}
```

## Monitoring and Maintenance

### Logs
```bash
# Application logs
sudo journalctl -u querybot -f

# Nginx logs
sudo tail -f /var/log/nginx/access.log
sudo tail -f /var/log/nginx/error.log
```

### Backup Strategy
```bash
# Database backup script
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
pg_dump -U querybot_user -h localhost querybot_prod > /backups/querybot_$DATE.sql

# Application backup
tar -czf /backups/app_$DATE.tar.gz /home/querybot/app
```

### Updates
```bash
# Update application
cd /home/querybot/app
sudo -u querybot git pull
sudo -u querybot ./venv/bin/pip install -r requirements.txt
sudo systemctl restart querybot

# Update database schema
sudo -u querybot ./venv/bin/alembic upgrade head
```

## Troubleshooting

### Common Issues

1. **Port already in use**
   ```bash
   sudo lsof -i :8000
   sudo kill -9 <PID>
   ```

2. **Database connection failed**
   - Check DATABASE_URL environment variable
   - Verify PostgreSQL is running: `sudo systemctl status postgresql`
   - Check database credentials

3. **Permission denied**
   - Ensure correct file permissions: `sudo chown -R querybot:querybot /home/querybot/app`
   - Check systemd service user permissions

4. **Memory issues**
   - Monitor memory usage: `htop`
   - Adjust PostgreSQL memory settings in `postgresql.conf`

### Performance Tuning

- **Database**: Configure connection pooling and query optimization
- **Application**: Implement caching and async processing
- **Server**: Adjust Nginx worker processes and PHP-FPM settings

## Security Checklist

- [ ] Change default database passwords
- [ ] Configure firewall rules
- [ ] Enable SSL/TLS encryption
- [ ] Set up log monitoring
- [ ] Implement backup strategy
- [ ] Regular security updates
- [ ] Configure rate limiting
- [ ] Set up intrusion detection