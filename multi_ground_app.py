#!/usr/bin/env python3
"""
Multi-Ground Cricket Match Tracker
Tracks multiple grounds in a single service instance
"""

import os
import json
from datetime import datetime
from typing import List, Dict
import requests
from bs4 import BeautifulSoup
from flask import Flask, jsonify, request
from apscheduler.schedulers.background import BackgroundScheduler

# Configuration - comma-separated list of grounds
GROUNDS = os.environ.get('GROUNDS', 'Old Kings Oval,Drummoyne Oval,Petersham Oval').split(',')
GROUNDS = [g.strip() for g in GROUNDS]  # Clean whitespace

PORT = int(os.environ.get('PORT', 5000))
UPDATE_INTERVAL = int(os.environ.get('UPDATE_INTERVAL_MINUTES', 60))

app = Flask(__name__)

# Cache for match data - one entry per ground
matches_cache = {}

for ground in GROUNDS:
    matches_cache[ground] = {
        'last_updated': None,
        'matches': []
    }


class PlayHQScraper:
    """Scraper for PlayHQ cricket fixtures"""
    
    BASE_URL = 'https://www.playhq.com/cricket-australia'
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def search_fixtures_for_ground(self, ground_name: str) -> List[Dict]:
        """Search fixtures for a specific ground"""
        matches = []
        
        try:
            # Your scraping logic here (same as before)
            # This is where you'd implement the actual scraping
            
            print(f"Searching for matches at: {ground_name}")
            
            # Placeholder - replace with actual implementation
            matches = []
            
        except Exception as e:
            print(f"Error scraping fixtures for {ground_name}: {e}")
        
        return matches
    
    def search_all_grounds(self, ground_names: List[str]) -> Dict[str, List[Dict]]:
        """
        More efficient: Fetch all fixtures once and filter for each ground
        This reduces requests to PlayHQ
        """
        results = {ground: [] for ground in ground_names}
        
        try:
            # Fetch all fixtures from Sydney associations
            # Then filter for each ground
            all_fixtures = self._fetch_all_sydney_fixtures()
            
            # Filter for each ground
            for fixture in all_fixtures:
                venue = fixture.get('ground', '').lower()
                
                for ground_name in ground_names:
                    if ground_name.lower() in venue:
                        results[ground_name].append(fixture)
            
        except Exception as e:
            print(f"Error in batch fetch: {e}")
        
        return results
    
    def _fetch_all_sydney_fixtures(self) -> List[Dict]:
        """Fetch all Sydney cricket fixtures"""
        # Implement your scraping logic here
        return []


def update_all_grounds():
    """Background task to update all grounds at once"""
    global matches_cache
    
    print(f"Updating matches for {len(GROUNDS)} grounds...")
    scraper = PlayHQScraper()
    
    # Efficient: Single fetch for all grounds
    all_results = scraper.search_all_grounds(GROUNDS)
    
    # Update cache for each ground
    for ground in GROUNDS:
        matches_cache[ground]['matches'] = all_results.get(ground, [])
        matches_cache[ground]['last_updated'] = datetime.now().isoformat()
        print(f"  {ground}: {len(all_results.get(ground, []))} matches")


@app.route('/api/grounds')
def list_grounds():
    """List all tracked grounds"""
    return jsonify({
        'grounds': GROUNDS,
        'count': len(GROUNDS)
    })


@app.route('/api/matches')
def get_all_matches():
    """Get matches for all grounds"""
    return jsonify({
        'grounds': matches_cache,
        'last_updated': datetime.now().isoformat()
    })


@app.route('/api/matches/<ground_slug>')
def get_ground_matches(ground_slug):
    """Get matches for a specific ground"""
    # Convert slug back to ground name
    ground_name = ground_slug.replace('-', ' ').title()
    
    # Find matching ground (case-insensitive)
    for ground in GROUNDS:
        if ground.lower() == ground_name.lower():
            return jsonify({
                'ground': ground,
                'last_updated': matches_cache[ground]['last_updated'],
                'matches': matches_cache[ground]['matches']
            })
    
    return jsonify({'error': 'Ground not found'}), 404


@app.route('/api/widget')
def get_combined_widget():
    """
    Combined widget showing all grounds
    Or specific ground if ?ground=name parameter provided
    """
    ground_filter = request.args.get('ground')
    
    if ground_filter:
        # Show specific ground
        for ground in GROUNDS:
            if ground.lower() == ground_filter.lower():
                return _render_ground_widget(ground)
        return f'<div>Ground "{ground_filter}" not found</div>'
    
    # Show all grounds
    html = '<div class="cricket-widget-all">'
    html += '<h2>🏏 Sydney Cricket Grounds</h2>'
    
    for ground in GROUNDS:
        html += _render_ground_widget(ground, compact=True)
    
    html += f'<small>Last updated: {datetime.now().strftime("%Y-%m-%d %H:%M")}</small>'
    html += '</div>'
    
    return html


def _render_ground_widget(ground: str, compact: bool = False) -> str:
    """Render widget for a single ground"""
    cache = matches_cache[ground]
    matches = cache['matches']
    
    if compact:
        # Compact view for combined display
        html = f'<div class="ground-section"><h4>{ground}</h4>'
        
        if not matches:
            html += '<p class="no-matches">No upcoming matches</p>'
        else:
            html += '<ul class="compact-list">'
            for match in matches[:3]:  # Show only next 3 in compact mode
                html += f'''
                <li>
                    <span class="date">{match.get('date')} {match.get('time')}</span>
                    <span class="teams">{match.get('home_team')} v {match.get('away_team')}</span>
                </li>
                '''
            html += '</ul>'
            
            if len(matches) > 3:
                html += f'<p class="more">+ {len(matches) - 3} more matches</p>'
        
        html += '</div>'
        
    else:
        # Full view for single ground
        html = f'<div class="cricket-widget"><h3>🏏 {ground}</h3>'
        
        if not matches:
            html += '<p>No upcoming matches found</p>'
        else:
            html += '<ul>'
            for match in matches[:10]:  # Show next 10
                html += f'''
                <li>
                    <strong>{match.get('date')} {match.get('time')}</strong><br>
                    {match.get('home_team')} vs {match.get('away_team')}<br>
                    <small>{match.get('competition')} - {match.get('grade')}</small>
                </li>
                '''
            html += '</ul>'
        
        html += f'<small>Last updated: {cache["last_updated"]}</small>'
        html += '</div>'
    
    return html


@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'ok',
        'grounds': GROUNDS,
        'ground_count': len(GROUNDS),
        'last_updated': {
            ground: matches_cache[ground]['last_updated']
            for ground in GROUNDS
        }
    })


def main():
    """Main application entry point"""
    update_all_grounds()
    
    scheduler = BackgroundScheduler()
    scheduler.add_job(update_all_grounds, 'interval', minutes=UPDATE_INTERVAL)
    scheduler.start()
    
    print(f"Multi-Ground Cricket Tracker starting...")
    print(f"Tracking {len(GROUNDS)} grounds:")
    for ground in GROUNDS:
        print(f"  - {ground}")
    print(f"Port: {PORT}")
    print(f"Update interval: {UPDATE_INTERVAL} minutes")
    
    app.run(host='0.0.0.0', port=PORT)


if __name__ == '__main__':
    main()
