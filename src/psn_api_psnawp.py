#!/usr/bin/env python3
"""
PlayStation Network API Client using PSNAWP
Get currently playing game on PS5

Requirements:
    pip install PSNAWP
"""

try:
    from psnawp_api import PSNAWP
    from psnawp_api.models.client import Client
    PSNAWP_AVAILABLE = True
except ImportError:
    PSNAWP_AVAILABLE = False

import json
import os


class PSNAPIClient:
    """PlayStation Network API Client using PSNAWP"""
    
    def __init__(self, npsso_token=None):
        """
        Initialize PSN API client using PSNAWP
        
        Args:
            npsso_token: NPSSO token from PlayStation Network
                        Get it from: https://ca.account.sony.com/api/v1/ssocookie
        """
        if not PSNAWP_AVAILABLE:
            raise ImportError("PSNAWP library not installed. Install with: pip install PSNAWP")
        
        self.npsso_token = npsso_token
        self.psnawp = None
        self.client = None
        
        self.config_file = 'psn_config.json'
        
        # Load saved token if available
        self.load_config()
        
        # Initialize PSNAWP
        if self.npsso_token:
            self.psnawp = PSNAWP(self.npsso_token)
            self.client = self.psnawp.me()
    
    def save_config(self):
        """Save NPSSO token to config file"""
        config = {
            'npsso_token': self.npsso_token
        }
        with open(self.config_file, 'w') as f:
            json.dump(config, f, indent=2)
        print(f"💾 Config saved to {self.config_file}")
    
    def load_config(self):
        """Load NPSSO token from config file"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    self.npsso_token = config.get('npsso_token')
                print(f"📂 Config loaded from {self.config_file}")
            except:
                pass
    
    def get_currently_playing(self):
        """
        Get currently playing game info using PSNAWP
        
        Returns:
            dict: Game information or None if not playing
        """
        try:
            if not self.client:
                if not self.npsso_token:
                    return {
                        'status': 'error',
                        'message': 'NPSSO token not configured'
                    }
                self.psnawp = PSNAWP(self.npsso_token)
                self.client = self.psnawp.me()
            
            # Get user's online status
            online_id = self.client.online_id
            print(f"🎮 Checking presence for {online_id}...")
            
            # Get presence info
            presence = self.client.get_presence()
            
            if not presence:
                return {
                    'status': 'offline',
                    'message': 'User is offline'
                }
            
            # Check if user is online
            if presence.get('primaryPlatformInfo'):
                platform_info = presence['primaryPlatformInfo']
                online_status = platform_info.get('onlineStatus', 'offline')
                platform = platform_info.get('platform', 'Unknown')
                
                if online_status != 'online':
                    return {
                        'status': 'offline',
                        'platform': platform,
                        'message': f'User is {online_status}'
                    }
                
                # Check if playing a game
                if presence.get('gameTitleInfoList'):
                    game_list = presence['gameTitleInfoList']
                    if game_list:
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
                
                return {
                    'status': 'online',
                    'platform': platform,
                    'playing': False,
                    'message': 'Online but not playing'
                }
            
            return {
                'status': 'offline',
                'message': 'User is offline'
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
   python3 psn_api_psnawp.py <your-npsso-token>

NOTE: Keep your NPSSO token private! Don't share it with anyone.
      It expires after some time, so you may need to get a new one.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")


if __name__ == '__main__':
    import sys
    
    print("=" * 70)
    print("  🎮 PlayStation Network API - Currently Playing Checker (PSNAWP)")
    print("=" * 70)
    print()
    
    if not PSNAWP_AVAILABLE:
        print("❌ PSNAWP library not installed")
        print()
        print("Install with:")
        print("  pip install PSNAWP")
        print("  or")
        print("  pip install --break-system-packages PSNAWP")
        print()
        sys.exit(1)
    
    if len(sys.argv) < 2:
        print("❌ No NPSSO token provided")
        print()
        get_npsso_instructions()
        sys.exit(1)
    
    npsso_token = sys.argv[1]
    
    try:
        # Initialize API
        psn = PSNAPIClient(npsso_token)
        psn.save_config()
        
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
