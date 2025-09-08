import os
from typing import Optional

class Config:
    """Configuration class for ChatEditor application"""
    
    # Google OAuth2 Configuration
    GOOGLE_CLIENT_ID: str = os.environ.get('GOOGLE_CLIENT_ID', '')
    GOOGLE_CLIENT_SECRET: str = os.environ.get('GOOGLE_CLIENT_SECRET', '')
    
    # Application Configuration
    FLASK_SECRET_KEY: str = os.environ.get('FLASK_SECRET_KEY', 'dev-secret-key-change-in-production')
    DEBUG: bool = os.environ.get('DEBUG', 'False').lower() == 'true'
    
    # Server Configuration
    HOST: str = os.environ.get('HOST', '0.0.0.0')
    PORT: int = int(os.environ.get('PORT', '5000'))
    
    # OAuth Redirect URI
    BASE_URL: str = os.environ.get('BASE_URL', 'http://localhost:5000')
    REDIRECT_URI: str = f"{BASE_URL}/api/auth/callback"
    
    # Logging Configuration
    LOG_LEVEL: str = os.environ.get('LOG_LEVEL', 'INFO')
    
    # Google Chat API Configuration
    CHAT_API_VERSION: str = 'v1'
    
    # Job Configuration
    JOB_TIMEOUT_MINUTES: int = int(os.environ.get('JOB_TIMEOUT_MINUTES', '30'))
    MAX_CONCURRENT_JOBS: int = int(os.environ.get('MAX_CONCURRENT_JOBS', '5'))
    
    # Rate Limiting (Google Chat API limits)
    SPACES_CREATE_RATE_LIMIT_PER_MINUTE: int = 35
    SPACES_CREATE_RATE_LIMIT_PER_HOUR: int = 800
    
    @classmethod
    def validate_config(cls) -> bool:
        """Validate that required configuration is present"""
        required_vars = [
            'GOOGLE_CLIENT_ID',
            'GOOGLE_CLIENT_SECRET'
        ]
        
        missing_vars = []
        for var in required_vars:
            if not getattr(cls, var):
                missing_vars.append(var)
        
        if missing_vars:
            print(f"❌ Missing required environment variables: {', '.join(missing_vars)}")
            print("Please check your .env file or environment variables.")
            return False
        
        return True
    
    @classmethod
    def get_oauth_config(cls) -> dict:
        """Get OAuth configuration for Google API client"""
        return {
            "web": {
                "client_id": cls.GOOGLE_CLIENT_ID,
                "client_secret": cls.GOOGLE_CLIENT_SECRET,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": [cls.REDIRECT_URI]
            }
        }
    
    @classmethod
    def print_config_summary(cls):
        """Print configuration summary (without secrets)"""
        print("🔧 ChatEditor Configuration:")
        print(f"   Host: {cls.HOST}:{cls.PORT}")
        print(f"   Debug: {cls.DEBUG}")
        print(f"   Base URL: {cls.BASE_URL}")
        print(f"   Redirect URI: {cls.REDIRECT_URI}")
        print(f"   Log Level: {cls.LOG_LEVEL}")
        print(f"   Google Client ID: {cls.GOOGLE_CLIENT_ID[:20]}..." if cls.GOOGLE_CLIENT_ID else "   Google Client ID: Not set")
        print(f"   Google Client Secret: {'✓ Set' if cls.GOOGLE_CLIENT_SECRET else '❌ Not set'}")
        print(f"   Job Timeout: {cls.JOB_TIMEOUT_MINUTES} minutes")
        print(f"   Max Concurrent Jobs: {cls.MAX_CONCURRENT_JOBS}")

# Load environment variables from .env file if it exists
def load_env_file(env_file: str = '.env') -> bool:
    """Load environment variables from .env file"""
    if not os.path.exists(env_file):
        return False
    
    try:
        with open(env_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    key = key.strip()
                    value = value.strip().strip('"').strip("'")
                    os.environ[key] = value
        return True
    except Exception as e:
        print(f"Warning: Could not load .env file: {e}")
        return False

# Auto-load .env file if it exists
load_env_file()