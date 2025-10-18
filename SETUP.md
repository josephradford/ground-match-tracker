# Cricket Ground Match Tracker - Setup Guide

## Overview
This service tracks cricket matches at a specific ground in Sydney by scraping PlayHQ/play.cricket.com.au and provides an API for Homepage dashboard integration.

## Files Structure

```
cricket-ground-tracker/
├── app.py                 # Main application
├── requirements.txt       # Python dependencies
├── Dockerfile            # Docker container
├── docker-compose.yml    # Easy deployment
├── .env.example          # Environment variables template
└── README.md            # This file
```

## requirements.txt

```
flask==3.0.0
requests==2.31.0
beautifulsoup4==4.12.2
apscheduler==3.10.4
lxml==4.9.3
```

## Dockerfile

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY app.py .

# Expose port
EXPOSE 5000

# Run application
CMD ["python", "app.py"]
```

## docker-compose.yml

```yaml
version: '3.8'

services:
  cricket-tracker:
    build: .
    container_name: cricket-ground-tracker
    restart: unless-stopped
    ports:
      - "5000:5000"
    environment:
      - GROUND_NAME=${GROUND_NAME:-Old Kings Oval}
      - PORT=5000
      - UPDATE_INTERVAL_MINUTES=60
    volumes:
      - ./app.py:/app/app.py:ro
```

## .env.example

```bash
# Ground name to track
GROUND_NAME=Old Kings Oval

# Port to run the service on
PORT=5000

# How often to check for new matches (in minutes)
UPDATE_INTERVAL_MINUTES=60
```

## Setup Instructions

### 1. Inspect PlayHQ Website Structure

Before the scraper will work, you need to determine how to extract fixture data:

**Option A: Find the API endpoints**
1. Visit https://www.playhq.com/cricket-australia
2. Open browser DevTools (F12)
3. Go to Network tab
4. Navigate to fixtures/competitions
5. Look for XHR/Fetch requests that return JSON data
6. Note the endpoint URLs and parameters

**Option B: Scrape HTML**
1. Find a page that lists fixtures (e.g., association or competition page)
2. Inspect the HTML structure
3. Identify CSS selectors for:
   - Match date/time
   - Teams
   - Venue/Ground
   - Competition/Grade
4. Update the scraper methods in app.py

### 2. Deploy with Docker

```bash
# Clone/create the directory
mkdir cricket-ground-tracker
cd cricket-ground-tracker

# Copy the app.py file
# Copy the supporting files

# Create .env file
cp .env.example .env
nano .env  # Edit with your ground name

# Build and run
docker-compose up -d

# Check logs
docker-compose logs -f
```

### 3. Test the Service

```bash
# Check health
curl http://localhost:5000/health

# Get matches JSON
curl http://localhost:5000/api/matches

# Get widget HTML
curl http://localhost:5000/api/widget
```

### 4. Integrate with Homepage

Add to your Homepage `services.yaml`:

```yaml
- Cricket at Old Kings Oval:
    icon: cricket.png
    href: http://cricket-tracker:5000/api/matches
    description: Upcoming matches
    widget:
      type: customapi
      url: http://cricket-tracker:5000/api/widget
      refreshInterval: 3600000  # 1 hour in milliseconds
```

Or use the iframe widget:

```yaml
- Cricket Matches:
    widget:
      type: iframe
      src: http://cricket-tracker:5000/api/widget
```

## Customization

### Multiple Grounds

To track multiple grounds, run multiple instances:

```yaml
services:
  cricket-old-kings:
    build: .
    environment:
      - GROUND_NAME=Old Kings Oval
      - PORT=5001
    ports:
      - "5001:5001"
  
  cricket-drummoyne:
    build: .
    environment:
      - GROUND_NAME=Drummoyne Oval
      - PORT=5002
    ports:
      - "5002:5002"
```

### Update Frequency

Adjust `UPDATE_INTERVAL_MINUTES` in .env:
- 60 = hourly (recommended)
- 360 = every 6 hours
- 1440 = daily

## Troubleshooting

### No matches found
1. Check if the ground name exactly matches what's on PlayHQ
2. Try variations: "Old Kings Oval" vs "Old King's Oval" vs "Kings Oval"
3. Check the logs for scraper errors
4. Verify you've updated the scraper methods with correct selectors

### Service won't start
1. Check Docker logs: `docker-compose logs`
2. Verify all dependencies are installed
3. Check port conflicts

### Scraping blocked
1. PlayHQ may rate-limit requests
2. Increase UPDATE_INTERVAL_MINUTES
3. Add random delays in scraper
4. Consider using a proxy

## Notes

- **This is a template**: The actual scraping logic needs to be completed after inspecting PlayHQ's structure
- **Respect the site**: Don't hammer the server with requests
- **Legal**: Web scraping may violate terms of service - use responsibly
- **Alternative**: Contact Cricket Australia about official API access

## Next Steps

1. Inspect PlayHQ website to find the best data source
2. Update the scraper methods in app.py
3. Test with your specific ground
4. Add error handling and logging
5. Consider caching results to disk for persistence across restarts
