import os
import sys
import json
from typing import Optional
from pathlib import Path

class Config:
    """Configuration class for ChatEditor application"""
    
    # Google OAuth2 Configuration - Primero intenta archivo empresa, luego .env
    GOOGLE_CLIENT_ID: str = ''
    GOOGLE_CLIENT_SECRET: str = ''
    ORGANIZATION_NAME: str = ''
    CORPORATE_DOMAIN: str = ''
    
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
    # For PyInstaller, check both current directory and _internal directory
    possible_paths = [
        env_file,  # Current directory
        os.path.join(os.path.dirname(__file__), env_file),  # Same dir as config.py
        os.path.join(os.path.dirname(os.path.abspath(__file__)), env_file),  # Absolute path
    ]
    
    # For PyInstaller executables, also check _internal directory
    if hasattr(sys, '_MEIPASS'):
        possible_paths.extend([
            os.path.join(sys._MEIPASS, env_file),
            os.path.join(os.path.dirname(sys.executable), '_internal', env_file),
        ])
    
    env_file_found = None
    for path in possible_paths:
        if os.path.exists(path):
            env_file_found = path
            break
    
    if not env_file_found:
        print(f"DEBUG: .env file not found. Checked paths: {possible_paths}")
        return False
    
    print(f"DEBUG: Loading .env from: {env_file_found}")
    
    try:
        with open(env_file_found, 'r', encoding='utf-8') as f:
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

def load_enterprise_credentials():
    """Carga credenciales de empresa desde archivo local"""
    # For PyInstaller, check both current directory and _internal directory
    possible_paths = [
        'empresa_credenciales.json',  # Current directory
        Path(__file__).parent / 'empresa_credenciales.json',  # Same dir as config.py
    ]
    
    # For PyInstaller executables, also check _internal directory
    if hasattr(sys, '_MEIPASS'):
        possible_paths.extend([
            Path(sys._MEIPASS) / 'empresa_credenciales.json',
            Path(os.path.dirname(sys.executable)) / '_internal' / 'empresa_credenciales.json',
        ])
    
    enterprise_file = None
    for path in possible_paths:
        if Path(path).exists():
            enterprise_file = Path(path)
            break
    
    if enterprise_file and enterprise_file.exists():
        try:
            with open(enterprise_file, 'r', encoding='utf-8') as f:
                creds = json.load(f)
                
            # Verificar si está configurado
            if creds.get('_configurado', False):
                Config.GOOGLE_CLIENT_ID = creds.get('google_client_id', '')
                Config.GOOGLE_CLIENT_SECRET = creds.get('google_client_secret', '')
                Config.ORGANIZATION_NAME = creds.get('organizacion', '')
                Config.CORPORATE_DOMAIN = creds.get('dominio_corporativo', '')
                print(f"OK Credenciales empresariales cargadas para: {Config.ORGANIZATION_NAME}")
                return True
            else:
                print("WARN Archivo empresa_credenciales.json encontrado pero no configurado")
                print("     IT debe completar las credenciales y cambiar '_configurado' a true")
                
        except Exception as e:
            print(f"ERROR Error cargando credenciales empresariales: {e}")
    
    # Fallback a variables de entorno/.env
    Config.GOOGLE_CLIENT_ID = os.environ.get('GOOGLE_CLIENT_ID', '')
    Config.GOOGLE_CLIENT_SECRET = os.environ.get('GOOGLE_CLIENT_SECRET', '')
    return False

# Auto-load credenciales (primero empresa, luego .env)
load_env_file()
load_enterprise_credentials()