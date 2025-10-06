import os
import json
import logging
from datetime import datetime
from typing import List, Dict, Optional, Tuple

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from config import Config

logger = logging.getLogger(__name__)

class GoogleChatClient:
    """Client for Google Chat API operations"""
    
    SCOPES = [
        'https://www.googleapis.com/auth/chat.spaces',
        'https://www.googleapis.com/auth/chat.memberships', 
        'https://www.googleapis.com/auth/chat.messages',
        'https://www.googleapis.com/auth/chat.delete',
        'https://www.googleapis.com/auth/chat.admin.spaces',
        'https://www.googleapis.com/auth/userinfo.email',
        'https://www.googleapis.com/auth/userinfo.profile',
        'https://www.googleapis.com/auth/spreadsheets',
        'openid'
    ]
    
    def __init__(self, credentials=None):
        self.credentials = credentials
        self.service = None
        
        if credentials:
            self._build_service()
    
    def _build_service(self):
        """Build the Google Chat API service"""
        try:
            # If credentials are stored as dict, convert to Credentials object
            if isinstance(self.credentials, dict):
                # Handle expiry field if present - remove it to avoid datetime issues
                credentials_info = self.credentials.copy()
                if 'expiry' in credentials_info:
                    # Remove expiry to avoid parsing issues - Google will handle token refresh
                    del credentials_info['expiry']
                
                self.credentials = Credentials.from_authorized_user_info(credentials_info, self.SCOPES)
            
            # Refresh credentials if needed
            if self.credentials and self.credentials.expired and self.credentials.refresh_token:
                self.credentials.refresh(Request())
            
            self.service = build('chat', 'v1', credentials=self.credentials)
            logger.info("Google Chat service built successfully")
            
        except Exception as e:
            logger.error(f"Error building Google Chat service: {e}")
            raise
    
    def get_authorization_url(self) -> str:
        """Get OAuth2 authorization URL"""
        try:
            flow = Flow.from_client_config(
                {
                    "web": {
                        "client_id": Config.GOOGLE_CLIENT_ID,
                        "client_secret": Config.GOOGLE_CLIENT_SECRET,
                        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                        "token_uri": "https://oauth2.googleapis.com/token",
                        "redirect_uris": [Config.REDIRECT_URI]
                    }
                },
                scopes=self.SCOPES
            )
            
            flow.redirect_uri = Config.REDIRECT_URI
            
            auth_url, _ = flow.authorization_url(
                access_type='offline',
                include_granted_scopes='true',
                prompt='consent'  # Force consent to get refresh token and new scopes
            )
            
            return auth_url
            
        except Exception as e:
            logger.error(f"Error generating authorization URL: {e}")
            raise
    
    def exchange_code(self, code: str) -> Tuple[Dict, Dict]:
        """Exchange authorization code for credentials"""
        try:
            flow = Flow.from_client_config(
                Config.get_oauth_config(),
                scopes=self.SCOPES
            )
            
            flow.redirect_uri = Config.REDIRECT_URI
            
            try:
                # Try to fetch token normally
                flow.fetch_token(code=code)
            except Exception as e:
                # If it fails due to scope validation, fetch manually and ignore the validation
                if "Scope has changed" in str(e):
                    logger.info("Scope validation error detected, fetching token without validation")
                    # Disable scope validation by modifying the session
                    flow.oauth2session._client.scope = None
                    # Manually fetch the token without scope validation
                    token_response = flow.oauth2session.fetch_token(
                        Config.get_oauth_config()['web']['token_uri'],
                        code=code,
                        client_secret=Config.GOOGLE_CLIENT_SECRET,
                        include_client_id=True
                    )
                    # Manually create credentials from the token response
                    flow.credentials = Credentials(
                        token=token_response.get('access_token'),
                        refresh_token=token_response.get('refresh_token'),
                        token_uri=Config.get_oauth_config()['web']['token_uri'],
                        client_id=Config.GOOGLE_CLIENT_ID,
                        client_secret=Config.GOOGLE_CLIENT_SECRET,
                        scopes=token_response.get('scope', '').split()
                    )
                else:
                    raise
            
            credentials = flow.credentials
            
            # Get user info
            user_service = build('oauth2', 'v2', credentials=credentials)
            user_info = user_service.userinfo().get().execute()
            
            # Convert credentials to dict for session storage
            credentials_dict = {
                'token': credentials.token,
                'refresh_token': credentials.refresh_token,
                'token_uri': credentials.token_uri,
                'client_id': credentials.client_id,
                'client_secret': credentials.client_secret,
                'scopes': credentials.scopes
            }
            
            return credentials_dict, user_info
            
        except Exception as e:
            logger.error(f"Error exchanging authorization code: {e}")
            raise
    
    def list_spaces(self) -> List[Dict]:
        """List all spaces the user has access to"""
        if not self.service:
            raise Exception("Service not initialized")
        
        try:
            spaces = []
            page_token = None
            
            while True:
                request = self.service.spaces().list(
                    pageSize=100,
                    pageToken=page_token
                    # Remove filter for now - will filter programmatically
                )
                
                response = request.execute()
                logger.info(f"API Response keys: {list(response.keys())}")
                logger.info(f"Full API response: {response}")
                
                if 'spaces' in response:
                    logger.info(f"Found {len(response['spaces'])} total spaces")
                    for space in response['spaces']:
                        space_type = space.get('spaceType', 'UNKNOWN')
                        logger.info(f"Space: {space.get('displayName', 'No name')} - Type: {space_type}")
                        
                        # Include ALL spaces for now to debug
                        space_data = {
                            'id': space['name'].split('/')[-1],
                            'name': space['name'],
                            'displayName': space.get('displayName', space.get('name', 'Sin nombre')),
                            'spaceType': space_type,
                            'threaded': space.get('threaded', False),
                            'createTime': space.get('createTime'),
                            'adminInstalled': space.get('adminInstalled', False),
                            'memberCount': space.get('membershipCount', {}).get('joinedDirectHumanUserCount', 0)
                        }
                        spaces.append(space_data)
                else:
                    logger.warning("No 'spaces' key in API response")
                
                page_token = response.get('nextPageToken')
                if not page_token:
                    break
            
            logger.info(f"Retrieved {len(spaces)} spaces")
            return spaces
            
        except HttpError as e:
            logger.error(f"HTTP error listing spaces: {e}")
            raise Exception(f"Error listing spaces: {e}")
        except Exception as e:
            logger.error(f"Error listing spaces: {e}")
            raise
    
    def get_space(self, space_name: str) -> Optional[Dict]:
        """Get details of a specific space"""
        if not self.service:
            raise Exception("Service not initialized")
        
        try:
            # Ensure proper space name format
            if not space_name.startswith('spaces/'):
                space_name = f'spaces/{space_name}'
            
            response = self.service.spaces().get(name=space_name).execute()
            
            space_data = {
                'id': response['name'].split('/')[-1],
                'name': response['name'],
                'displayName': response.get('displayName', 'Sin nombre'),
                'spaceType': response.get('spaceType', 'ROOM'),
                'threaded': response.get('threaded', False),
                'createTime': response.get('createTime'),
                'adminInstalled': response.get('adminInstalled', False)
            }
            
            return space_data
            
        except HttpError as e:
            if e.resp.status == 404:
                logger.warning(f"Space {space_name} not found")
                return None
            logger.error(f"HTTP error getting space: {e}")
            raise Exception(f"Error getting space: {e}")
        except Exception as e:
            logger.error(f"Error getting space {space_name}: {e}")
            raise
    
    def create_space(self, space_config: Dict) -> Optional[Dict]:
        """Create a new space"""
        if not self.service:
            raise Exception("Service not initialized")
        
        try:
            body = {
                'spaceType': space_config.get('spaceType', 'ROOM'),
                'displayName': space_config.get('displayName', 'Espacio Renovado'),
                'externalUserAllowed': space_config.get('externalUserAllowed', True)  # Permitir miembros externos
            }
            
            # Add optional parameters
            if 'threaded' in space_config:
                body['threaded'] = space_config['threaded']
            
            response = self.service.spaces().create(body=body).execute()
            
            space_data = {
                'id': response['name'].split('/')[-1],
                'name': response['name'],
                'displayName': response.get('displayName', ''),
                'spaceType': response.get('spaceType', 'ROOM'),
                'threaded': response.get('threaded', False),
                'createTime': response.get('createTime')
            }
            
            logger.info(f"Created space: {space_data['displayName']} ({space_data['name']})")
            return space_data
            
        except HttpError as e:
            logger.error(f"HTTP error creating space: {e}")
            raise Exception(f"Error creating space: {e}")
        except Exception as e:
            logger.error(f"Error creating space: {e}")
            raise
    
    def delete_space(self, space_name: str) -> bool:
        """Delete a space"""
        if not self.service:
            raise Exception("Service not initialized")
        
        try:
            # Ensure proper space name format
            if not space_name.startswith('spaces/'):
                space_name = f'spaces/{space_name}'
            
            self.service.spaces().delete(name=space_name).execute()
            logger.info(f"Deleted space: {space_name}")
            return True
            
        except HttpError as e:
            if e.resp.status == 404:
                logger.warning(f"Space {space_name} not found for deletion")
                return True  # Consider it successful if already deleted
            logger.error(f"HTTP error deleting space: {e}")
            raise Exception(f"Error deleting space: {e}")
        except Exception as e:
            logger.error(f"Error deleting space {space_name}: {e}")
            raise
    
    def list_members(self, space_name: str) -> List[Dict]:
        """List all members of a space"""
        if not self.service:
            raise Exception("Service not initialized")
        
        try:
            # Ensure proper space name format
            if not space_name.startswith('spaces/'):
                space_name = f'spaces/{space_name}'
            
            members = []
            page_token = None
            
            while True:
                request = self.service.spaces().members().list(
                    parent=space_name,
                    pageSize=100,
                    pageToken=page_token
                )
                
                response = request.execute()
                
                if 'memberships' in response:
                    for membership in response['memberships']:
                        member_data = {
                            'name': membership['name'],
                            'state': membership.get('state', 'UNKNOWN'),
                            'role': membership.get('role', 'ROLE_MEMBER'),
                            'createTime': membership.get('createTime'),
                            'member': {
                                'name': membership.get('member', {}).get('name', ''),
                                'displayName': membership.get('member', {}).get('displayName', 'Usuario desconocido'),
                                'type': membership.get('member', {}).get('type', 'HUMAN')
                            }
                        }
                        members.append(member_data)
                
                page_token = response.get('nextPageToken')
                if not page_token:
                    break
            
            logger.info(f"Retrieved {len(members)} members for space {space_name}")
            return members
            
        except HttpError as e:
            logger.error(f"HTTP error listing members: {e}")
            raise Exception(f"Error listing members: {e}")
        except Exception as e:
            logger.error(f"Error listing members for space {space_name}: {e}")
            raise
    
    def add_member(self, space_name: str, user_name: str) -> bool:
        """Add a member to a space"""
        if not self.service:
            raise Exception("Service not initialized")
        
        try:
            # Ensure proper space name format
            if not space_name.startswith('spaces/'):
                space_name = f'spaces/{space_name}'
            
            body = {
                'member': {
                    'name': user_name,
                    'type': 'HUMAN'
                }
            }
            
            response = self.service.spaces().members().create(
                parent=space_name,
                body=body
            ).execute()
            
            logger.info(f"Added member {user_name} to space {space_name}")
            return True
            
        except HttpError as e:
            if e.resp.status == 409:
                # Member already exists
                logger.info(f"Member {user_name} already exists in space {space_name}")
                return True
            logger.error(f"HTTP error adding member: {e}")
            raise Exception(f"Error adding member: {e}")
        except Exception as e:
            logger.error(f"Error adding member {user_name} to space {space_name}: {e}")
            raise
    
    def remove_member(self, space_name: str, membership_name: str) -> bool:
        """Remove a member from a space"""
        if not self.service:
            raise Exception("Service not initialized")
        
        try:
            self.service.spaces().members().delete(name=membership_name).execute()
            logger.info(f"Removed member {membership_name} from space {space_name}")
            return True
            
        except HttpError as e:
            if e.resp.status == 404:
                logger.warning(f"Membership {membership_name} not found")
                return True
            logger.error(f"HTTP error removing member: {e}")
            raise Exception(f"Error removing member: {e}")
        except Exception as e:
            logger.error(f"Error removing member {membership_name}: {e}")
            raise
    
    def list_messages(self, space_name: str, before_date: Optional[datetime] = None, page_size: int = 100) -> List[Dict]:
        """List messages in a space, optionally filtering by date"""
        if not self.service:
            raise Exception("Service not initialized")
        
        try:
            # Ensure proper space name format
            if not space_name.startswith('spaces/'):
                space_name = f'spaces/{space_name}'
            
            logger.info(f"Listing messages for {space_name}, before_date: {before_date}")
            
            messages = []
            page_token = None
            
            while True:
                request = self.service.spaces().messages().list(
                    parent=space_name,
                    pageSize=page_size,
                    pageToken=page_token,
                    orderBy='createTime desc'
                )
                
                response = request.execute()
                
                if 'messages' in response:
                    logger.info(f"Found {len(response['messages'])} messages in this page")
                    
                    for message in response['messages']:
                        message_date = datetime.fromisoformat(
                            message.get('createTime', '').replace('Z', '+00:00')
                        )
                        
                        logger.debug(f"Evaluating message from {message_date}")
                        
                        # If filtering by date, only include messages before the cutoff date
                        if before_date:
                            if message_date < before_date:
                                messages.append(message)
                                logger.debug(f"Including message from {message_date} (before {before_date})")
                            else:
                                logger.debug(f"Skipping message from {message_date} (after {before_date})")
                        else:
                            # No date filter, include all messages
                            messages.append(message)
                        
                        # If we only need 1 message (for latest date), break early
                        if page_size == 1 and len(messages) >= 1:
                            logger.debug("Got 1 message as requested, breaking early")
                            return messages
                
                # Check for next page
                page_token = response.get('nextPageToken')
                logger.debug(f"Next page token: {page_token}")
                if not page_token:
                    break
            
            logger.info(f"Total messages found: {len(messages)}")
            
            # Debug: show date range of messages found
            if messages:
                dates = [datetime.fromisoformat(msg.get('createTime', '').replace('Z', '+00:00')) for msg in messages]
                oldest = min(dates)
                newest = max(dates)
                logger.info(f"Message date range: {oldest} to {newest}")
            else:
                logger.warning("No messages found in this space")
            
            return messages
            
        except HttpError as e:
            logger.error(f"HTTP error listing messages: {e}")
            raise Exception(f"Error listing messages: {e}")
        except Exception as e:
            logger.error(f"Error listing messages for space {space_name}: {e}")
            raise
    
    def delete_message(self, message_name: str) -> bool:
        """Delete a specific message"""
        if not self.service:
            raise Exception("Service not initialized")
        
        try:
            self.service.spaces().messages().delete(name=message_name).execute()
            logger.debug(f"Deleted message: {message_name}")
            
            # Pequeño delay para evitar rate limiting
            import time
            time.sleep(0.1)  # 100ms entre mensajes
            
            return True
        except HttpError as e:
            if e.resp.status == 503:  # Service unavailable
                logger.warning(f"Service temporarily unavailable, retrying in 2s...")
                import time
                time.sleep(2)
                try:
                    self.service.spaces().messages().delete(name=message_name).execute()
                    logger.debug(f"Deleted message on retry: {message_name}")
                    return True
                except:
                    logger.error(f"Failed to delete on retry: {message_name}")
                    return False
            else:
                logger.error(f"HTTP error deleting message: {e}")
                return False
        except Exception as e:
            logger.error(f"Error deleting message {message_name}: {e}")
            return False