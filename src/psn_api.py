#!/usr/bin/env python3
"""
PlayStation Network API Client
Get currently playing game on PS5

Requirements:
    pip install requests
"""

import requests
import json
import time
from datetime import datetime
import os

class PSNAPI:
    """PlayStation Network API Client"""
    
    def __init__(self, npsso_token=None):
        """
        Initialize PSN API client
        
        Args:
            npsso_token: NPSSO token from PlayStation Network
                        Get it from: https://ca.account.sony.com/api/v1/ssocookie
        """
        self.npsso_token = npsso_token
        self.access_token = None
        self.refresh_token = None
        self.token_expiry = None
        self.user_id = None
        
        self.config_file = 'psn_config.json'
        
        # Load saved tokens if available
        self.load_config()
    
    def save_config(self):
        """Save tokens to config file"""
        config = {
            'npsso_token': self.npsso_token,
            'access_token': self.access_token,
            'refresh_token': self.refresh_token,
            'token_expiry': self.token_expiry,
            'user_id': self.user_id
        }
        with open(self.config_file, 'w') as f:
            json.dump(config, f, indent=2)
        print(f"💾 Config saved to {self.config_file}")
    
    def load_config(self):
        """Load tokens from config file"""
        if os.path.exists(self.config_file):
            with open(self.config_file, 'r') as f:
                config = json.load(f)
                self.npsso_token = config.get('npsso_token')
                self.access_token = config.get('access_token')
                self.refresh_token = config.get('refresh_token')
                self.token_expiry = config.get('token_expiry')
                self.user_id = config.get('user_id')
            print(f"📂 Config loaded from {self.config_file}")
    
    def get_access_token(self):
        """
        Exchange NPSSO token for access token
        
        Returns:
            dict: Token response with access_token and refresh_token
        """
        if not self.npsso_token:
            raise ValueError("NPSSO token is required. Get it from PlayStation website.")
        
        url = 'https://ca.account.sony.com/api/authz/v3/oauth/token'
        headers = {
            'Content-Type': 'application/x-www-form-urlencoded',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        data = {
            'code': self.npsso_token,
            'redirect_uri': 'com.scee.psxandroid.scecompcall://redirect',
            'grant_type': 'authorization_code',
            'token_format': 'jwt'
        }
        
        print("🔐 Getting access token...")
        response = requests.post(url, headers=headers, data=data)
        
        if response.status_code != 200:
            raise Exception(f"Failed to get access token: {response.text}")
        
        result = response.json()
        self.access_token = result['access_token']
        self.refresh_token = result['refresh_token']
        self.token_expiry = time.time() + result['expires_in']
        
        print("✅ Access token obtained")
        self.save_config()
        
        return result
    
    def refresh_access_token(self):
        """Refresh expired access token"""
        if not self.refresh_token:
            return self.get_access_token()
        
        url = 'https://ca.account.sony.com/api/authz/v3/oauth/token'
        headers = {
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        
        data = {
            'refresh_token': self.refresh_token,
            'grant_type': 'refresh_token',
            'scope': 'psn:mobile.v2.core psn:clientapp',
            'token_format': 'jwt'
        }
        
        print("🔄 Refreshing access token...")
        response = requests.post(url, headers=headers, data=data)
        
        if response.status_code != 200:
            print("⚠️  Refresh failed, getting new token...")
            return self.get_access_token()
        
        result = response.json()
        self.access_token = result['access_token']
        self.refresh_token = result['refresh_token']
        self.token_expiry = time.time() + result['expires_in']
        
        print("✅ Token refreshed")
        self.save_config()
        
        return result
    
    def ensure_token(self):
        """Ensure we have a valid access token"""
        if not self.access_token:
            self.get_access_token()
        elif self.token_expiry and time.time() >= self.token_expiry - 300:
            # Refresh if token expires in less than 5 minutes
            self.refresh_access_token()
    
    def get_user_id(self):
        """Get current user's PSN ID"""
        self.ensure_token()
        
        url = 'https://m.np.playstation.com/api/userProfile/v1/internal/users/me/profiles'
        headers = {
            'Authorization': f'Bearer {self.access_token}'
        }
        
        response = requests.get(url, headers=headers)
        
        if response.status_code != 200:
            raise Exception(f"Failed to get user ID: {response.text}")
        
        result = response.json()
        self.user_id = result['profile']['onlineId']
        self.save_config()
        
        return self.user_id
    
    def get_presence(self, user_id=None):
        """
        Get user's current presence (online status and playing game)
        
        Args:
            user_id: PSN Online ID (defaults to current user)
        
        Returns:
            dict: Presence information including currently playing game
        """
        self.ensure_token()
        
        if not user_id:
            if not self.user_id:
                self.get_user_id()
            user_id = self.user_id
        
        url = f'https://m.np.playstation.com/api/userProfile/v1/internal/users/{user_id}/basicPresences'
        headers = {
            'Authorization': f'Bearer {self.access_token}'
        }
        
        print(f"🎮 Getting presence for {user_id}...")
        response = requests.get(url, headers=headers)
        
        if response.status_code != 200:
            raise Exception(f"Failed to get presence: {response.text}")
        
        return response.json()
    
    def get_currently_playing(self):
        """
        Get currently playing game info
        
        Returns:
            dict: Game information or None if not playing
        """
        try:
            presence = self.get_presence()
            
            # Check if user is online
            if not presence.get('basicPresence'):
                return {
                    'status': 'offline',
                    'message': 'User is offline'
                }
            
            basic = presence['basicPresence']
            
            # Check platform info
            platform_info = basic.get('primaryPlatformInfo', {})
            online_status = platform_info.get('onlineStatus', 'offline')
            platform = platform_info.get('platform', 'Unknown')
            
            if online_status != 'online':
                return {
                    'status': 'offline',
                    'platform': platform,
                    'message': f'User is {online_status}'
                }
            
            # Check if playing a game
            game_list = basic.get('gameTitleInfoList', [])
            if not game_list:
                return {
                    'status': 'online',
                    'platform': platform,
                    'playing': False,
                    'message': 'Online but not playing'
                }
            
            # Get current game
            current_game = game_list[0]
            
            return {
                'status': 'online',
                'platform': platform,
                'playing': True,
                'game': {
                    'title': current_game.get('titleName', 'Unknown Game'),
                    'id': current_game.get('npTitleId', ''),
                    'format': current_game.get('format', 'PS5'),
                    'started': current_game.get('launchDate', ''),
                    'concept_icon': current_game.get('npTitleIconUrl', '')
                }
            }
            
        except Exception as e:
            return {
                'status': 'error',
                'message': str(e)
            }


def get_npsso_instructions():
    """Print instructions for getting NPSSO token"""
    print("""
╔══════════════════════════════════════════════════════════════╗
║           How to get NPSSO Token from PlayStation            ║
╚══════════════════════════════════════════════════════════════╝

1. Open your browser and go to:
   https://www.playstation.com/

2. Click "Sign In" and log in with your PSN account

3. After logging in, go to this URL:
   https://ca.account.sony.com/api/v1/ssocookie

4. You will see a JSON response like:
   {"npsso":"<long-string-of-characters>"}

5. Copy the value inside the quotes (the long string)

6. Run this script with:
   python3 psn_api.py <your-npsso-token>

NOTE: Keep your NPSSO token private! Don't share it with anyone.
      It expires after some time, so you may need to get a new one.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")


if __name__ == '__main__':
    import sys
    
    print("=" * 70)
    print("  🎮 PlayStation Network API - Currently Playing Checker")
    print("=" * 70)
    print()
    
    if len(sys.argv) < 2:
        print("❌ No NPSSO token provided")
        print()
        get_npsso_instructions()
        sys.exit(1)
    
    npsso_token = sys.argv[1]
    
    try:
        # Initialize API
        psn = PSNAPI(npsso_token)
        
        # Get currently playing
        result = psn.get_currently_playing()
        
        print()
        print("=" * 70)
        print("  📊 Result:")
        print("=" * 70)
        print()
        print(json.dumps(result, indent=2, ensure_ascii=False))
        print()
        
        if result.get('playing'):
            game = result['game']
            print(f"🎮 Currently Playing: {game['title']}")
            print(f"   Platform: {result['platform']}")
            print(f"   Format: {game['format']}")
            print()
        elif result['status'] == 'online':
            print(f"💚 Online on {result['platform']} but not playing")
            print()
        else:
            print(f"⚫ {result['message']}")
            print()
        
    except Exception as e:
        print(f"❌ Error: {e}")
        print()
        get_npsso_instructions()
        sys.exit(1)
