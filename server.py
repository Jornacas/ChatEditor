from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from google_chat_client import GoogleChatClient
import os
import uuid
import threading
import time
from datetime import datetime
import logging
from config import Config

app = Flask(__name__)
app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'dev-secret-key-change-in-production')

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# Global job storage (in production, use Redis or database)
jobs = {}

class RenewalJob:
    def __init__(self, job_id, space_ids, filters, job_type='renewal'):
        self.job_id = job_id
        self.space_ids = space_ids
        self.filters = filters
        self.job_type = job_type  # 'renewal' o 'clean'
        self.status = 'pending'  # pending, running, completed, failed
        self.progress = {
            'overall': {'current': 0, 'total': len(space_ids), 'message': 'Iniciando...'},
            'spaces': {space_id: {'status': 'pending', 'message': ''} for space_id in space_ids}
        }
        self.result = None
        self.error = None
        self.created_at = datetime.now()

def get_chat_client():
    """Get authenticated Google Chat client from session"""
    if 'credentials' not in session:
        return None
    
    try:
        return GoogleChatClient(credentials=session['credentials'])
    except Exception as e:
        logger.error(f"Error creating chat client: {e}")
        return None

@app.route('/')
def index():
    """Serve the main application page"""
    return render_template('index.html')

@app.route('/api/auth/status')
def auth_status():
    """Check if user is authenticated"""
    if 'credentials' in session:
        return jsonify({
            'authenticated': True,
            'user_email': session.get('user_email')
        })
    
    return jsonify({'authenticated': False})

@app.route('/api/auth/login')
def auth_login():
    """Start OAuth flow"""
    try:
        client = GoogleChatClient()
        auth_url = client.get_authorization_url()
        
        return jsonify({
            'success': True,
            'auth_url': auth_url
        })
    except Exception as e:
        logger.error(f"Error starting OAuth flow: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/auth/callback', methods=['GET', 'POST'])
def auth_callback():
    """Handle OAuth callback"""
    try:
        code = request.args.get('code')
        if not code:
            raise ValueError('No authorization code received')
        
        client = GoogleChatClient()
        credentials, user_info = client.exchange_code(code)
        
        # Store credentials in session
        session['credentials'] = credentials
        session['user_email'] = user_info.get('email')
        
        logger.info(f"User authenticated: {user_info.get('email')}")
        
        # If it's a GET request (from Google redirect), redirect to main page
        if request.method == 'GET':
            return redirect('/')
        
        # If it's a POST request (from AJAX), return JSON
        return jsonify({
            'success': True,
            'user_email': user_info.get('email')
        })
        
    except Exception as e:
        logger.error(f"OAuth callback error: {e}")
        if request.method == 'GET':
            return f'''
            <!DOCTYPE html>
            <html><head><title>Error de autenticación</title></head>
            <body>
            <h1>Error de autenticación</h1>
            <p>Error: {str(e)}</p>
            <p><a href="/">Volver al inicio</a></p>
            </body></html>
            '''
        
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/api/auth/logout', methods=['POST'])
def auth_logout():
    """Logout user"""
    session.clear()
    return jsonify({'success': True})

@app.route('/api/spaces')
def list_spaces():
    """List all Google Chat spaces"""
    try:
        client = get_chat_client()
        if not client:
            return jsonify({
            'success': False,
            'error': 'Not authenticated'
        }), 401
    
        all_spaces = client.list_spaces()
        
        # Filter out DIRECT_MESSAGE types - only show group spaces
        spaces = [space for space in all_spaces if space.get('spaceType') != 'DIRECT_MESSAGE']
        
        logger.info(f"Returning {len(spaces)} group spaces (filtered out {len(all_spaces) - len(spaces)} direct messages)")
        
        return jsonify({
            'success': True,
            'spaces': spaces
        })
        
    except Exception as e:
        logger.error(f"Error listing spaces: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/spaces/renew', methods=['POST'])
def renew_spaces():
    """Renew selected spaces"""
    try:
        data = request.json
        space_ids = data.get('space_ids', [])
        filters = data.get('filters', {})
        
        if not space_ids:
            return jsonify({'success': False, 'error': 'No spaces selected'})
        
        client = get_chat_client()
        if not client:
            return jsonify({'success': False, 'error': 'Not authenticated'})
        
        # Create background job
        job_id = str(uuid.uuid4())
        job = RenewalJob(job_id, space_ids, filters)
        jobs[job_id] = job
        
        # Start background thread
        thread = threading.Thread(
            target=execute_renewal_job,
            args=(job_id, client, space_ids, filters)
        )
        thread.daemon = True
        thread.start()
        
        return jsonify({'success': True, 'job_id': job_id})
        
    except Exception as e:
        logger.error(f"Error starting renewal: {e}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/spaces/clean', methods=['POST'])
def clean_spaces():
    """Clean messages in selected spaces by date"""
    try:
        data = request.json
        space_ids = data.get('space_ids', [])
        
        # Support for both individual dates and global date
        space_dates = data.get('space_dates', {})  # Dict: {space_id: date}
        global_date = data.get('global_date')  # Fallback date
        clean_date = data.get('clean_date')  # Legacy support
        
        filter_type = data.get('filter_type', 'before')  # 'before' o 'specificDay'

        if not space_ids:
            return jsonify({'success': False, 'error': 'No spaces selected'})

        # Check if we have any date specification
        if not space_dates and not global_date and not clean_date:
            return jsonify({'success': False, 'error': 'No date specified'})

        client = get_chat_client()
        if not client:
            return jsonify({'success': False, 'error': 'Not authenticated'})

        # Create background job with individual dates support
        job_config = {
            'space_dates': space_dates,
            'global_date': global_date or clean_date,  # Use global_date or fallback to clean_date
            'filter_type': filter_type
        }
        
        job_id = str(uuid.uuid4())
        job = RenewalJob(job_id, space_ids, job_config, job_type='clean')
        jobs[job_id] = job

        # Start background thread with new signature
        thread = threading.Thread(
            target=execute_clean_job,
            args=(job_id, client, space_ids, space_dates, global_date or clean_date, filter_type)
        )
        thread.daemon = True
        thread.start()

        return jsonify({'success': True, 'job_id': job_id})

    except Exception as e:
        logger.error(f"Error starting clean: {e}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/jobs/<job_id>/status')
def get_job_status(job_id):
    """Get status of renewal job"""
    if job_id not in jobs:
        return jsonify({
            'success': False,
            'error': 'Job not found'
        }), 404
    
    job = jobs[job_id]
    response = {
        'status': job.status,
        'progress': job.progress
    }
    
    if job.status == 'completed' and job.result:
        response['result'] = job.result
    elif job.status == 'failed' and job.error:
        response['error'] = job.error
    
    return jsonify(response)

def execute_renewal_job(job_id, client, space_ids, filters):
    """Execute the space renewal process in background"""
    job = jobs[job_id]
    job.status = 'running'
    
    try:
        logger.info(f"Starting renewal job {job_id} for {len(space_ids)} spaces")
        
        results = {
            'renewed_spaces': [],
            'failed_spaces': [],
            'summary': ''
        }
        
        for i, space_id in enumerate(space_ids):
            job.progress['overall']['current'] = i
            job.progress['overall']['message'] = f'Procesando espacio {i+1} de {len(space_ids)}'
            job.progress['spaces'][space_id]['status'] = 'running'
            
            try:
                # Get original space details
                original_space = client.get_space(space_id)
                if not original_space:
                    raise Exception(f"Space {space_id} not found")
                
                job.progress['spaces'][space_id]['message'] = f'Clonando: {original_space.get("displayName", "Sin nombre")}'
                
                # Create new space with same configuration
                new_space = client.create_space({
                    'displayName': original_space.get('displayName', ''),
                    'spaceType': original_space.get('spaceType', 'ROOM'),
                    'threaded': original_space.get('threaded', False),
                    'externalUserAllowed': original_space.get('externalUserAllowed', True)
                })
                
                if not new_space:
                    raise Exception("Failed to create new space")
                
                # Get members to migrate
                original_members = client.list_members(space_id)
                logger.info(f"Retrieved {len(original_members)} members from space {space_id}")
                
                filtered_members = filter_members(original_members, filters)
                
                job.progress['spaces'][space_id]['message'] = f'Migrando {len(filtered_members)} miembros...'
                
                # Add filtered members to new space
                members_added = 0
                members_failed = 0
                
                for member in filtered_members:
                    try:
                        member_name = member['member']['name']
                        if not member_name or member_name == '':
                            members_failed += 1
                            continue
                        
                        if client.add_member(new_space['name'], member_name):
                            members_added += 1
                        else:
                            members_failed += 1
                    except Exception:
                        members_failed += 1
                
                job.progress['spaces'][space_id]['message'] = f'Eliminando espacio original...'
                try:
                    client.delete_space(space_id)
                    deletion_success = True
                except Exception as delete_error:
                    logger.warning(f"Could not delete original space {space_id}: {delete_error}")
                    deletion_success = False
                
                results['renewed_spaces'].append({
                    'original_name': original_space.get('displayName', 'Sin nombre'),
                    'original_space_id': space_id,
                    'new_space_id': new_space['name'],
                    'members_added': members_added,
                    'members_failed': members_failed,
                    'original_deleted': deletion_success
                })
                
                job.progress['spaces'][space_id]['status'] = 'completed'
                job.progress['spaces'][space_id]['message'] = f'{members_added} miembros migrados.'
                
            except Exception as space_error:
                logger.error(f"Failed to renew space {space_id}: {space_error}")
                results['failed_spaces'].append({
                    'space_id': space_id,
                    'error': str(space_error)
                })
                job.progress['spaces'][space_id]['status'] = 'failed'
                job.progress['spaces'][space_id]['message'] = str(space_error)
        
        job.progress['overall']['current'] = len(space_ids)
        job.progress['overall']['message'] = 'Completado'
        
        successful = len(results['renewed_spaces'])
        failed = len(results['failed_spaces'])
        results['summary'] = f'{successful} espacios renovados exitosamente, {failed} fallidos'
        
        job.result = results
        job.status = 'completed'
        
        logger.info(f"Renewal job {job_id} completed: {results['summary']}")
        
    except Exception as e:
        logger.error(f"Renewal job {job_id} failed: {e}")
        job.status = 'failed'
        job.error = str(e)

def filter_members(members, filters):
    """Filter members based on provided criteria"""
    filtered = members.copy()
    
    logger.info(f"filter_members called with {len(members)} members")
    logger.info(f"Filters received: {filters}")
    
    # Si no hay filtros activos, devolver todos los miembros
    if not filters.get('excludeInactive', False) and not filters.get('onlyCurrentMonitors', False):
        logger.info(f"No filters active, keeping all {len(filtered)} members")
        return filtered
    
    if filters.get('excludeInactive', False):
        # Filter out inactive members (members with state != 'JOINED')
        original_count = len(filtered)
        filtered = [member for member in filtered if member.get('state', 'UNKNOWN') == 'JOINED']
        logger.info(f"Excluded inactive members: {original_count} -> {len(filtered)}")
    
    if filters.get('onlyCurrentMonitors', False):
        # Filter to only current monitors/managers (role = 'ROLE_MANAGER')
        original_count = len(filtered)
        filtered = [member for member in filtered if member.get('role', 'ROLE_MEMBER') == 'ROLE_MANAGER']
        logger.info(f"Filtered to only monitors: {original_count} -> {len(filtered)}")
    
    logger.info(f"Final filtered member count: {len(filtered)}")
    return filtered

def execute_clean_job(job_id, client, space_ids, space_dates, global_date, filter_type='before'):
    """Execute the message cleaning process in background with individual dates support"""
    job = jobs[job_id]
    job.status = 'running'

    try:
        logger.info(f"Starting clean job {job_id} for {len(space_ids)} spaces")
        logger.info(f"Individual dates: {space_dates}")
        logger.info(f"Global fallback date: {global_date}")

        from datetime import datetime, timezone

        results = {
            'cleaned_spaces': [],
            'failed_spaces': [],
            'summary': ''
        }

        for i, space_id in enumerate(space_ids):
            job.progress['overall']['current'] = i
            job.progress['overall']['message'] = f'Limpiando espacio {i+1} de {len(space_ids)}'
            job.progress['spaces'][space_id]['status'] = 'running'

            try:
                # Determine date for this specific space
                space_date = space_dates.get(space_id, global_date)
                if not space_date:
                    raise Exception(f"No date specified for space {space_id}")
                
                try:
                    clean_datetime = datetime.strptime(space_date, '%Y-%m-%d').replace(tzinfo=timezone.utc)
                except ValueError:
                    raise Exception(f"Invalid date format for space {space_id}: {space_date}")

                space = client.get_space(space_id)
                if not space:
                    raise Exception(f"Space {space_id} not found")

                space_name = space.get('displayName', 'Sin nombre')
                job.progress['spaces'][space_id]['message'] = f'Buscando mensajes en {space_name} (fecha: {space_date})...'

                all_messages = client.list_messages(space_id, before_date=None)
                messages_to_delete = []
                for msg in all_messages:
                    msg_date = datetime.fromisoformat(msg.get('createTime', '').replace('Z', '+00:00'))
                    if (filter_type == 'before' and msg_date <= clean_datetime) or \
                       (filter_type == 'specificDay' and msg_date.date() == clean_datetime.date()):
                        messages_to_delete.append(msg)

                job.progress['spaces'][space_id]['message'] = f'Eliminando {len(messages_to_delete)} mensajes...'

                deleted_count = 0
                failed_count = 0
                for message in messages_to_delete:
                    if client.delete_message(message['name']):
                        deleted_count += 1
                    else:
                        failed_count += 1

                results['cleaned_spaces'].append({
                    'space_name': space_name,
                    'space_id': space_id,
                    'clean_date': space_date,
                    'messages_deleted': deleted_count,
                    'messages_failed': failed_count
                })
                
                job.progress['spaces'][space_id]['status'] = 'completed'
                job.progress['spaces'][space_id]['message'] = f'{deleted_count} mensajes eliminados (fecha: {space_date}).'

            except Exception as space_error:
                logger.error(f"Failed to clean space {space_id}: {space_error}")
                results['failed_spaces'].append({
                    'space_id': space_id,
                    'error': str(space_error)
                })
                job.progress['spaces'][space_id]['status'] = 'failed'
                job.progress['spaces'][space_id]['message'] = str(space_error)

        job.progress['overall']['current'] = len(space_ids)
        job.progress['overall']['message'] = 'Limpieza completada'

        total_deleted = sum(s['messages_deleted'] for s in results['cleaned_spaces'])
        results['summary'] = f"Limpieza completada: {len(results['cleaned_spaces'])} espacios procesados. Total de mensajes eliminados: {total_deleted}"

        job.status = 'completed'
        job.result = results

        logger.info(f"Clean job {job_id} completed: {results['summary']}")

    except Exception as e:
        logger.error(f"Clean job {job_id} failed: {e}")
        job.status = 'failed'
        job.error = str(e)

@app.route('/api/spaces/<space_id>/latest-message-date')
def get_latest_message_date(space_id):
    """Get the date of the most recent message in a space"""
    try:
        client = get_chat_client()
        if not client:
            return jsonify({'success': False, 'error': 'Not authenticated'})
        
        logger.info(f"🔍 Getting latest message date for space {space_id}")
        
        # Get recent messages (limit 1 to get the most recent)
        messages = client.list_messages(space_id, before_date=None, page_size=1)
        
        if not messages:
            return jsonify({
                'success': True,
                'latest_date': None,
                'message': 'No messages found in space'
            })
        
        # Get the most recent message date
        latest_message = messages[0]
        latest_date = latest_message.get('createTime', '')
        
        # Convert to readable format
        from datetime import datetime
        if latest_date:
            # Parse Google's datetime format and convert to YYYY-MM-DD
            dt = datetime.fromisoformat(latest_date.replace('Z', '+00:00'))
            readable_date = dt.strftime('%Y-%m-%d')
        else:
            readable_date = None
        
        return jsonify({
            'success': True,
            'latest_date': readable_date,
            'latest_datetime': latest_date,
            'message_count': len(messages)
        })
        
    except Exception as e:
        logger.error(f"❌ Error getting latest message date for space {space_id}: {e}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/debug/messages/<space_id>')
def debug_messages(space_id):
    """Debug endpoint to check what messages are available"""
    try:
        client = get_chat_client()
        if not client:
            return jsonify({'success': False, 'error': 'Not authenticated'})
        
        logger.info(f"🔍 DEBUG: Checking messages in space {space_id}")
        
        # Get all messages without any filtering
        messages = client.list_messages(space_id, before_date=None)
        
        # Prepare debug info
        debug_info = {
            'space_id': space_id,
            'total_messages': len(messages),
            'messages': [],
            'date_range': {}
        }
        
        # Get date range if we have messages
        if messages:
            dates = []
            for msg in messages:
                try:
                    msg_date = datetime.fromisoformat(msg.get('createTime', '').replace('Z', '+00:00'))
                    dates.append(msg_date)
                except:
                    pass
            
            if dates:
                debug_info['date_range'] = {
                    'oldest': min(dates).isoformat(),
                    'newest': max(dates).isoformat(),
                    'total_dates': len(dates)
                }
        
        for i, msg in enumerate(messages):
            msg_info = {
                'index': i,
                'id': msg.get('name', 'Unknown'),
                'createTime': msg.get('createTime', 'Unknown'),
                'text': msg.get('text', '')[:100] + '...' if len(msg.get('text', '')) > 100 else msg.get('text', ''),
                'sender': msg.get('sender', {}).get('displayName', 'Unknown')
            }
            debug_info['messages'].append(msg_info)
        
        return jsonify({'success': True, 'debug': debug_info})
        
    except Exception as e:
        logger.error(f"Debug error: {e}")
        return jsonify({'success': False, 'error': str(e)})

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    logger.error(f"Internal server error: {error}")
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    # Ensure required environment variables are set
    required_vars = ['GOOGLE_CLIENT_ID', 'GOOGLE_CLIENT_SECRET']
    missing_vars = [var for var in required_vars if not os.environ.get(var)]
    
    if missing_vars:
        logger.error(f"Missing required environment variables: {', '.join(missing_vars)}")
        logger.error("Please check your .env file and ensure all required variables are set")
        import sys
        sys.exit(1)
    
    logger.info("Starting ChatEditor server...")
    
    # Abrir el navegador automáticamente
    import webbrowser
    import threading
    def open_browser():
        import time
        time.sleep(1.5)  # Esperar a que el servidor se inicie
        webbrowser.open('http://localhost:5000')
    
    # Abrir el navegador en un hilo separado
    threading.Thread(target=open_browser, daemon=True).start()
    
    app.run(debug=True, host='0.0.0.0', port=5000)