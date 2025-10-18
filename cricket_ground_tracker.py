#!/usr/bin/env python3
"""
Cricket Ground Match Tracker
Scrapes PlayHQ/play.cricket.com.au for matches at a specific ground
and serves the data for Homepage dashboard integration.

IMPORTANT: This requires inspecting the actual PlayHQ site to determine
the correct scraping approach. The methods below show different strategies.
"""

import os
import json
from datetime import datetime
from typing import List, Dict
import requests
from bs4 import BeautifulSoup
from flask import Flask, jsonify
from apscheduler.schedulers.background import BackgroundScheduler

# Configuration
GROUND_NAME = os.environ.get('GROUND_NAME', 'Old Kings Oval')
PORT = int(os.environ.get('PORT', 5000))
UPDATE_INTERVAL = int(os.environ.get('UPDATE_INTERVAL_MINUTES', 60))

app = Flask(__name__)

# Cache for match data
matches_cache = {
    'last_updated': None,
    'matches': []
}


class PlayHQScraper:
    """Scraper for PlayHQ cricket fixtures"""
    
    BASE_URL = 'https://www.playhq.com/cricket-australia'
    
    def __init__(self, ground_name: str):
        self.ground_name = ground_name
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def search_by_venue_page(self) -> List[Dict]:
        """
        Strategy 1: Find a venue-specific page on PlayHQ
        You'll need to find the venue ID for your ground first
        """
        matches = []
        
        try:
            # Example: Find venue ID by searching
            # The actual implementation depends on PlayHQ's structure
            
            # Once you have a venue ID, construct the URL
            # venue_url = f"{self.BASE_URL}/venue/{venue_id}/fixtures"
            
            print(f"Searching for matches at: {self.ground_name}")
            
        except Exception as e:
            print(f"Error in venue search: {e}")
        
        return matches
    
    def search_all_fixtures_and_filter(self) -> List[Dict]:
        """
        Strategy 2: Get all Sydney fixtures and filter by ground
        This is less efficient but more reliable
        """
        matches = []
        
        try:
            # Find a competition or association page for Sydney cricket
            # Example URL structure (you need to verify this)
            sydney_url = f"{self.BASE_URL}/org/sydney-cricket-association/fixtures"
            
            response = self.session.get(sydney_url, timeout=15)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Parse fixtures and filter by ground name
                # The actual selectors depend on PlayHQ's HTML structure
                fixture_elements = soup.find_all('div', class_='fixture-item')  # Example selector
                
                for element in fixture_elements:
                    ground = element.find('span', class_='venue-name')  # Example
                    
                    if ground and self.ground_name.lower() in ground.text.lower():
                        match = self._parse_fixture_element(element)
                        if match:
                            matches.append(match)
                
        except Exception as e:
            print(f"Error scraping fixtures: {e}")
        
        return matches
    
    def try_api_endpoint(self) -> List[Dict]:
        """
        Strategy 3: Try to find PlayHQ API endpoints
        Use browser dev tools to monitor network requests on PlayHQ site
        """
        matches = []
        
        try:
            # PlayHQ likely has internal APIs for loading fixture data
            # Monitor the network tab when browsing fixtures to find endpoints
            
            # Example of what you might find:
            api_url = "https://www.playhq.com/api/games/search"
            
            params = {
                'venue_name': self.ground_name,
                'from_date': datetime.now().strftime('%Y-%m-%d'),
                'sport': 'cricket'
            }
            
            response = self.session.get(api_url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                matches = self._parse_api_data(data)
                
        except Exception as e:
            print(f"Error with API endpoint: {e}")
        
        return matches
    
    def _parse_fixture_element(self, element) -> Dict:
        """Parse a single fixture from HTML"""
        try:
            # Adjust selectors based on actual HTML structure
            return {
                'date': element.find('span', class_='date').text,
                'time': element.find('span', class_='time').text,
                'home_team': element.find('span', class_='home-team').text,
                'away_team': element.find('span', class_='away-team').text,
                'competition': element.find('span', class_='competition').text,
                'grade': element.find('span', class_='grade').text,
                'ground': self.ground_name,
                'status': 'scheduled'
            }
        except Exception as e:
            print(f"Error parsing fixture: {e}")
            return None
    
    def _parse_api_data(self, data: dict) -> List[Dict]:
        """Parse fixture data from API response"""
        matches = []
        
        # Adjust based on actual API structure
        for game in data.get('games', []):
            matches.append({
                'date': game.get('date'),
                'time': game.get('time'),
                'home_team': game.get('homeTeam', {}).get('name'),
                'away_team': game.get('awayTeam', {}).get('name'),
                'competition': game.get('competition', {}).get('name'),
                'grade': game.get('grade'),
                'ground': game.get('venue', {}).get('name'),
                'status': game.get('status')
            })
        
        return matches


def update_matches():
    """Background task to update match data"""
    global matches_cache
    
    print(f"Updating matches for {GROUND_NAME}...")
    scraper = PlayHQScraper(GROUND_NAME)
    
    # Try different strategies in order of preference
    matches = scraper.try_api_endpoint()
    
    if not matches:
        matches = scraper.search_by_venue_page()
    
    if not matches:
        matches = scraper.search_all_fixtures_and_filter()
    
    matches_cache['matches'] = matches
    matches_cache['last_updated'] = datetime.now().isoformat()
    
    print(f"Found {len(matches)} matches")


@app.route('/api/matches')
def get_matches():
    """API endpoint for Homepage integration"""
    return jsonify({
        'ground': GROUND_NAME,
        'last_updated': matches_cache['last_updated'],
        'matches': matches_cache['matches']
    })


@app.route('/api/widget')
def get_widget():
    """
    Homepage widget-compatible endpoint
    Returns HTML formatted for Homepage
    """
    matches = matches_cache['matches']
    
    if not matches:
        return f'''
        <div class="cricket-widget">
            <h3>{GROUND_NAME}</h3>
            <p>No upcoming matches found</p>
            <small>Last updated: {matches_cache['last_updated']}</small>
        </div>
        '''
    
    html = f'<div class="cricket-widget"><h3>🏏 {GROUND_NAME}</h3><ul>'
    
    for match in matches[:5]:
        html += f'''
        <li>
            <strong>{match.get('date')} {match.get('time')}</strong><br>
            {match.get('home_team')} vs {match.get('away_team')}<br>
            <small>{match.get('competition')} - {match.get('grade')}</small>
        </li>
        '''
    
    html += f'</ul><small>Last updated: {matches_cache["last_updated"]}</small></div>'
    
    return html


@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'ok',
        'ground': GROUND_NAME,
        'last_updated': matches_cache['last_updated']
    })


def main():
    """Main application entry point"""
    update_matches()
    
    scheduler = BackgroundScheduler()
    scheduler.add_job(update_matches, 'interval', minutes=UPDATE_INTERVAL)
    scheduler.start()
    
    print(f"Cricket Ground Tracker starting...")
    print(f"Ground: {GROUND_NAME}")
    print(f"Port: {PORT}")
    print(f"Update interval: {UPDATE_INTERVAL} minutes")
    
    app.run(host='0.0.0.0', port=PORT)


if __name__ == '__main__':
    main()
