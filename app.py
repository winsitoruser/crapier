"""
Flask Web App untuk Telegram Scraper
Web interface untuk scraping member grup Telegram
"""

from flask import Flask, render_template, request, jsonify, send_file, redirect
from flask_cors import CORS
import asyncio
import os
from datetime import datetime
from telethon import TelegramClient
from telethon.tl.functions.channels import GetParticipantsRequest
from telethon.tl.types import ChannelParticipantsSearch
from telethon.errors import FloodWaitError
import pandas as pd
from dotenv import load_dotenv
import json
from rate_limiter import rate_limiter
import database as db

# Load environment variables
load_dotenv()

# Initialize database
db.init_database()

app = Flask(__name__)
CORS(app)

# Telegram credentials
API_ID = os.getenv('TELEGRAM_API_ID')
API_HASH = os.getenv('TELEGRAM_API_HASH')
PHONE = os.getenv('TELEGRAM_PHONE')

# Global client
client = None
scraping_status = {
    'is_scraping': False,
    'progress': 0,
    'total': 0,
    'current': 0,
    'message': 'Idle'
}

# Message queue status
message_queue_status = {
    'is_running': False,
    'total_contacts': 0,
    'sent': 0,
    'failed': 0,
    'queued': 0,
    'current_contact': None,
    'progress_percentage': 0,
    'estimated_time_remaining': 0,
    'start_time': None,
    'queue': [],
    'sent_list': [],
    'failed_list': [],
    'current_delay': 0,
    'safety_status': 'NORMAL'
}

# Message templates storage (in production, use database)
message_templates = []
message_history = []

async def init_client():
    """
    Initialize and return Telegram client.
    Creates a fresh client for the current event loop to avoid conflicts.
    """
    try:
        # Always create a fresh client with the current loop
        # This avoids "event loop must not change" errors
        loop = asyncio.get_event_loop()
        new_client = TelegramClient('web_session', API_ID, API_HASH, loop=loop)
        
        # Connect and start
        await new_client.connect()
        
        # Check if already authorized
        if not await new_client.is_user_authorized():
            print("[CLIENT] Not authorized, starting auth flow...")
            await new_client.start(phone=PHONE)
        
        print("[CLIENT] Client ready")
        return new_client
        
    except Exception as e:
        print(f"[INIT_CLIENT ERROR] {e}")
        import traceback
        traceback.print_exc()
        raise

def run_async(coro):
    """
    Run async function in a completely separate thread with fresh event loop.
    This avoids all conflicts with Telethon's internal event loop.
    """
    import threading
    
    result = None
    error = None
    
    def run_in_thread():
        nonlocal result, error
        try:
            # Create completely fresh event loop for this thread
            new_loop = asyncio.new_event_loop()
            asyncio.set_event_loop(new_loop)
            
            # Run the coroutine
            result = new_loop.run_until_complete(coro)
            
            # Clean up
            new_loop.close()
        except Exception as e:
            error = e
            print(f"[run_async THREAD ERROR] {e}")
            import traceback
            traceback.print_exc()
    
    # Run in separate thread
    thread = threading.Thread(target=run_in_thread, daemon=True)
    thread.start()
    thread.join(timeout=300)  # 5 minute timeout
    
    if thread.is_alive():
        raise TimeoutError("Async operation timed out after 5 minutes")
    
    if error:
        raise error
    
    return result

async def get_group_members(group_username, max_members=None):
    """Scrape members from Telegram group with intelligent rate limiting"""
    global scraping_status
    
    try:
        print(f"[SCRAPE] Starting scrape for: {group_username}")
        scraping_status['is_scraping'] = True
        scraping_status['message'] = 'Connecting to Telegram...'
        scraping_status['progress'] = 0
        
        # Initialize client with error handling
        try:
            client = await init_client()
            if not client.is_connected():
                await client.connect()
        except Exception as e:
            print(f"[SCRAPE ERROR] Failed to connect client: {e}")
            scraping_status['message'] = f'Connection failed: {str(e)}'
            scraping_status['is_scraping'] = False
            return None
        
        # Clean group username
        if group_username.startswith('https://t.me/'):
            group_username = group_username.replace('https://t.me/', '')
        if group_username.startswith('@'):
            group_username = group_username[1:]
        
        scraping_status['message'] = f'Getting group info: {group_username}'
        
        # Rate limit: Get entity
        await rate_limiter.wait_if_needed('get_entity')
        
        # Get group
        group = await client.get_entity(group_username)
        rate_limiter.record_success()
        
        total_members = group.participants_count if hasattr(group, 'participants_count') else 0
        
        scraping_status['total'] = total_members
        scraping_status['message'] = f'Scraping {total_members} members...'
        
        all_participants = []
        offset = 0
        limit = 200  # Increased from 100 for faster scraping
        
        while True:
            try:
                # Minimal delay for speed (Telegram allows ~20 requests/sec)
                await asyncio.sleep(0.1)  # 100ms delay = fast but safe
                
                participants = await client(GetParticipantsRequest(
                    channel=group,
                    filter=ChannelParticipantsSearch(''),
                    offset=offset,
                    limit=limit,
                    hash=0
                ))
                
                rate_limiter.record_success()
                
                if not participants.users:
                    break
                
                # Check if we've reached max_members limit
                if max_members and len(all_participants) >= max_members:
                    print(f"[SCRAPE] Reached max limit: {max_members} members")
                    break
                
                for user in participants.users:
                    member_data = {
                        'id': user.id,
                        'username': user.username if user.username else '',
                        'first_name': user.first_name if user.first_name else '',
                        'last_name': user.last_name if user.last_name else '',
                        'phone': user.phone if hasattr(user, 'phone') and user.phone else '',
                        'is_bot': user.bot if hasattr(user, 'bot') else False,
                        'is_verified': user.verified if hasattr(user, 'verified') else False,
                        'is_premium': user.premium if hasattr(user, 'premium') else False,
                        'status': str(user.status) if hasattr(user, 'status') else '',
                    }
                    all_participants.append(member_data)
                
                offset += len(participants.users)
                scraping_status['current'] = len(all_participants)
                scraping_status['progress'] = int((len(all_participants) / total_members) * 100) if total_members > 0 else 0
                scraping_status['message'] = f'Scraped {len(all_participants)} / {total_members} members'
                
            except FloodWaitError as e:
                scraping_status['message'] = f'FloodWait: waiting {e.seconds}s...'
                await rate_limiter.handle_flood_wait(e.seconds)
                continue
            except Exception as e:
                rate_limiter.record_error()
                scraping_status['message'] = f'Error: {str(e)}'
                break
        
        scraping_status['is_scraping'] = False
        scraping_status['progress'] = 100
        scraping_status['message'] = f'Completed! Total: {len(all_participants)} members'
        
        # Disconnect client to clean up
        try:
            await client.disconnect()
            print("[SCRAPE] Client disconnected")
        except:
            pass
        
        return all_participants
        
    except FloodWaitError as e:
        print(f"[SCRAPE ERROR] FloodWait: {e.seconds}s")
        rate_limiter.record_error()
        scraping_status['is_scraping'] = False
        scraping_status['message'] = f'Rate limited. Please wait {e.seconds} seconds.'
        
        # Cleanup
        try:
            if 'client' in locals():
                await client.disconnect()
        except:
            pass
        
        return None
    except Exception as e:
        print(f"[SCRAPE ERROR] Exception: {e}")
        import traceback
        traceback.print_exc()
        rate_limiter.record_error()
        scraping_status['is_scraping'] = False
        scraping_status['message'] = f'Error: {str(e)}'
        
        # Cleanup
        try:
            if 'client' in locals():
                await client.disconnect()
        except:
            pass
        
        return None

@app.route('/')
def dashboard():
    """Dashboard page - Modern V2"""
    return render_template('dashboard_v2.html')

@app.route('/my-groups')
def my_groups():
    """My groups page"""
    return render_template('groups.html')

@app.route('/scraper')
def scraper():
    """Scraper page"""
    return render_template('scraper_page.html')

@app.route('/contacts')
def contacts():
    """Contacts page"""
    return render_template('contacts_page_new.html')

@app.route('/messages')
def messages():
    """Messages page - redirect to compose"""
    return redirect('/messages/compose')

@app.route('/messages/compose')
def messages_compose():
    """Messages Compose page"""
    return render_template('messages/compose.html')

@app.route('/messages/templates')
def messages_templates():
    """Messages Templates page"""
    return render_template('messages/templates.html')

@app.route('/messages/history')
def messages_history():
    """Messages History page"""
    return render_template('messages/history.html')

@app.route('/messages/analytics')
def messages_analytics():
    """Messages Analytics page"""
    return render_template('messages/analytics.html')

@app.route('/rate-limiter')
def rate_limiter_page():
    """Rate limiter monitor page"""
    return render_template('rate_limiter_page.html')

@app.route('/api/status')
def get_status():
    """Get scraping status"""
    return jsonify(scraping_status)

@app.route('/api/test', methods=['GET', 'POST'])
def test_endpoint():
    """Test endpoint to verify server is responding"""
    return jsonify({
        'success': True,
        'message': 'Server is working!',
        'timestamp': datetime.now().isoformat()
    })

@app.route('/api/scrape', methods=['POST'])
def scrape():
    """Start scraping"""
    try:
        data = request.json
        if not data:
            return jsonify({'success': False, 'error': 'Invalid request data'}), 400
            
        group_username = data.get('group_username')
        max_members = data.get('max_members', None)  # Optional limit for faster scraping
        
        if not group_username:
            return jsonify({'success': False, 'error': 'Group username is required'}), 400
        
        print(f"[SCRAPE ENDPOINT] Starting scrape for: {group_username} (max: {max_members or 'unlimited'})")
        
        # Run async function with proper error handling
        try:
            print(f"[SCRAPE ENDPOINT] Calling run_async...")
            members = run_async(get_group_members(group_username, max_members))
            print(f"[SCRAPE ENDPOINT] run_async completed, got {len(members) if members else 0} members")
        except TimeoutError as e:
            print(f"[SCRAPE ENDPOINT] Timeout error: {e}")
            return jsonify({
                'success': False,
                'error': 'Scraping timed out after 5 minutes'
            }), 500
        except Exception as e:
            print(f"[SCRAPE ENDPOINT] Error in run_async: {e}")
            import traceback
            traceback.print_exc()
            return jsonify({
                'success': False,
                'error': f'Scraping failed: {str(e)}'
            }), 500
        
        if members is None:
            return jsonify({
                'success': False,
                'error': scraping_status.get('message', 'Unknown error occurred')
            }), 500
        
        if len(members) == 0:
            return jsonify({
                'success': False,
                'error': 'No members found in this group'
            }), 404
        
        # Save to file
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'telegram_members_{timestamp}'
        
        # Save to different formats
        df = pd.DataFrame(members)
        
        # Excel
        excel_file = f'output/{filename}.xlsx'
        os.makedirs('output', exist_ok=True)
        df.to_excel(excel_file, index=False, engine='openpyxl')
        
        # CSV
        csv_file = f'output/{filename}.csv'
        df.to_csv(csv_file, index=False, encoding='utf-8-sig')
        
        # JSON
        json_file = f'output/{filename}.json'
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(members, f, ensure_ascii=False, indent=2)
        
        print(f"Scraping completed: {len(members)} members saved")
        
        return jsonify({
            'success': True,
            'total': len(members),
            'files': {
                'excel': excel_file,
                'csv': csv_file,
                'json': json_file
            },
            'preview': members[:10]  # First 10 members as preview
        })
    except Exception as e:
        error_msg = str(e)
        print(f"[SCRAPE ENDPOINT ERROR] {error_msg}")
        import traceback
        traceback.print_exc()
        
        # Return user-friendly error
        if "event loop" in error_msg.lower():
            error_msg = "Internal error with async processing. Please try again."
        elif "timeout" in error_msg.lower():
            error_msg = "Request timed out. The group might be too large."
        elif "flood" in error_msg.lower():
            error_msg = "Rate limited by Telegram. Please wait a moment and try again."
        
        return jsonify({
            'success': False,
            'error': error_msg
        }), 500

@app.route('/api/download/<file_type>/<filename>')
def download(file_type, filename):
    """Download scraped data"""
    file_path = f'output/{filename}'
    
    if not os.path.exists(file_path):
        return jsonify({'error': 'File not found'}), 404
    
    return send_file(file_path, as_attachment=True)

@app.route('/api/check-auth')
def check_auth():
    """Check if Telegram is authenticated"""
    try:
        if not API_ID or not API_HASH or not PHONE:
            return jsonify({
                'authenticated': False,
                'message': 'API credentials not configured'
            })
        
        return jsonify({
            'authenticated': True,
            'phone': PHONE
        })
    except Exception as e:
        return jsonify({
            'authenticated': False,
            'message': str(e)
        })

# Removed duplicate - using database-integrated version below

async def fetch_groups():
    """Fetch all groups/channels and save to database"""
    try:
        client = await init_client()
        
        # Wait before fetching (rate limiting)
        await rate_limiter.wait_if_needed('get_dialogs')
        
        dialogs = await client.get_dialogs()
        rate_limiter.record_success()
        
        groups_list = []
        for dialog in dialogs:
            if dialog.is_group or dialog.is_channel:
                group_data = {
                    'telegram_id': dialog.id,
                    'title': dialog.title,
                    'username': dialog.entity.username if hasattr(dialog.entity, 'username') else None,
                    'type': 'channel' if dialog.is_channel else 'group',
                    'member_count': getattr(dialog.entity, 'participants_count', 0),
                    'description': getattr(dialog.entity, 'about', None) if hasattr(dialog.entity, 'about') else None
                }
                
                # Save to database
                db.save_group(group_data)
                
                # Format for frontend (match expected fields)
                groups_list.append({
                    'id': dialog.id,
                    'name': dialog.title,  # Frontend expects 'name'
                    'title': dialog.title,
                    'username': group_data['username'],
                    'type': group_data['type'],
                    'is_channel': dialog.is_channel,  # Frontend expects 'is_channel'
                    'participants_count': group_data['member_count'],
                    'member_count': group_data['member_count']
                })
        
        # Log activity
        db.log_activity('groups_sync', 'Groups Synced', f'Synced {len(groups_list)} groups from Telegram')
        
        # Sort by member count (descending)
        groups_list.sort(key=lambda x: x.get('member_count', 0), reverse=True)
        
        # Disconnect client
        try:
            await client.disconnect()
            print("[FETCH_GROUPS] Client disconnected")
        except:
            pass
        
        return groups_list
        
    except Exception as e:
        rate_limiter.record_error()
        print(f"[ERROR] fetch_groups: {e}")
        import traceback
        traceback.print_exc()
        
        # Cleanup on error
        try:
            if 'client' in locals():
                await client.disconnect()
        except:
            pass
        
        return []

@app.route('/api/add-contacts', methods=['POST'])
def add_contacts():
    """Add users to contacts (BEWARE: Rate limited!)"""
    try:
        data = request.json
        user_ids = data.get('user_ids', [])
        
        if not user_ids:
            return jsonify({'error': 'No user IDs provided'}), 400
        
        result = run_async(add_contacts_async(user_ids))
        
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

async def add_contacts_async(user_ids):
    """Add multiple users to contacts with intelligent rate limiting"""
    from telethon.tl.functions.contacts import ImportContactsRequest
    from telethon.tl.types import InputPhoneContact
    from telethon.errors import FloodWaitError
    
    try:
        client = await init_client()
        
        results = {
            'success': 0,
            'failed': 0,
            'errors': [],
            'rate_limit_info': {}
        }
        
        for user_id in user_ids:
            try:
                # Rate limit: Get entity
                await rate_limiter.wait_if_needed('get_entity')
                
                # Get user info
                user = await client.get_entity(user_id)
                rate_limiter.record_success()
                
                if not user.phone:
                    results['failed'] += 1
                    results['errors'].append(f"User {user_id} has no phone number")
                    continue
                
                # Rate limit: Add contact
                await rate_limiter.wait_if_needed('add_contact')
                
                # Add to contacts
                contact = InputPhoneContact(
                    client_id=user.id,
                    phone=user.phone,
                    first_name=user.first_name or "Contact",
                    last_name=user.last_name or ""
                )
                
                await client(ImportContactsRequest([contact]))
                rate_limiter.record_success()
                results['success'] += 1
                
            except FloodWaitError as e:
                results['errors'].append(f"FloodWait: waiting {e.seconds}s")
                await rate_limiter.handle_flood_wait(e.seconds)
                continue
            except Exception as e:
                rate_limiter.record_error()
                results['failed'] += 1
                results['errors'].append(f"User {user_id}: {str(e)}")
        
        # Add rate limiter status to results
        results['rate_limit_info'] = rate_limiter.get_status()
        
        return results
        
    except Exception as e:
        return {'error': str(e)}

@app.route('/api/send-messages', methods=['POST'])
def send_messages():
    """Send messages to multiple users (BEWARE: Can get you banned!)"""
    try:
        data = request.json
        user_ids = data.get('user_ids', [])
        message = data.get('message', '')
        delay = data.get('delay', 5)  # Default 5 seconds delay
        
        if not user_ids:
            return jsonify({'error': 'No user IDs provided'}), 400
        
        if not message:
            return jsonify({'error': 'Message is required'}), 400
        
        result = run_async(send_messages_async(user_ids, message, delay))
        
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

async def send_messages_async(user_ids, message, delay):
    """Send message to multiple users with intelligent rate limiting and queue tracking"""
    from telethon.errors import FloodWaitError, UserPrivacyRestrictedError
    import time
    
    global message_queue_status
    
    try:
        client = await init_client()
        
        # Initialize queue status
        message_queue_status['is_running'] = True
        message_queue_status['total_contacts'] = len(user_ids)
        message_queue_status['sent'] = 0
        message_queue_status['failed'] = 0
        message_queue_status['queued'] = len(user_ids)
        message_queue_status['queue'] = [{'id': uid, 'status': 'queued'} for uid in user_ids]
        message_queue_status['sent_list'] = []
        message_queue_status['failed_list'] = []
        message_queue_status['start_time'] = datetime.now()
        message_queue_status['current_delay'] = delay
        
        results = {
            'success': 0,
            'failed': 0,
            'errors': [],
            'sent_to': [],
            'rate_limit_info': {}
        }
        
        for idx, user_id in enumerate(user_ids):
            try:
                # Update current contact
                message_queue_status['current_contact'] = user_id
                message_queue_status['queued'] = len(user_ids) - idx
                
                # Rate limit: Get entity
                await rate_limiter.wait_if_needed('get_entity')
                
                # Get user entity
                user = await client.get_entity(user_id)
                rate_limiter.record_success()
                
                # Get effective delay from rate limiter
                effective_delay = rate_limiter._calculate_adaptive_delay(
                    rate_limiter.delays.get('send_message', 10.0)
                )
                message_queue_status['current_delay'] = effective_delay
                
                # Rate limit: Send message (most critical!)
                await rate_limiter.wait_if_needed('send_message')
                
                # Send message
                await client.send_message(user, message)
                rate_limiter.record_success()
                
                # Update success
                results['success'] += 1
                message_queue_status['sent'] += 1
                
                user_info = {
                    'id': user.id,
                    'name': f"{user.first_name or ''} {user.last_name or ''}".strip(),
                    'username': user.username or '',
                    'timestamp': datetime.now().isoformat()
                }
                
                results['sent_to'].append(user_info)
                message_queue_status['sent_list'].append(user_info)
                
                # Update queue item status
                for item in message_queue_status['queue']:
                    if item['id'] == user_id:
                        item['status'] = 'sent'
                        break
                
                # Calculate progress
                total_processed = message_queue_status['sent'] + message_queue_status['failed']
                message_queue_status['progress_percentage'] = int(
                    (total_processed / message_queue_status['total_contacts']) * 100
                )
                
                # Estimate remaining time
                if message_queue_status['sent'] > 0:
                    elapsed = (datetime.now() - message_queue_status['start_time']).total_seconds()
                    avg_time_per_contact = elapsed / total_processed
                    remaining_contacts = message_queue_status['total_contacts'] - total_processed
                    message_queue_status['estimated_time_remaining'] = int(
                        avg_time_per_contact * remaining_contacts
                    )
                
                # Additional user-specified delay
                if delay > 0:
                    await asyncio.sleep(delay)
                
            except FloodWaitError as e:
                error_msg = f"FloodWait: waiting {e.seconds}s"
                results['errors'].append(error_msg)
                
                # Mark as failed temporarily
                message_queue_status['failed'] += 1
                message_queue_status['failed_list'].append({
                    'id': user_id,
                    'reason': error_msg,
                    'timestamp': datetime.now().isoformat()
                })
                
                for item in message_queue_status['queue']:
                    if item['id'] == user_id:
                        item['status'] = 'flood_wait'
                        break
                
                await rate_limiter.handle_flood_wait(e.seconds)
                
                # Retry after flood wait
                message_queue_status['failed'] -= 1
                continue
                
            except UserPrivacyRestrictedError:
                rate_limiter.record_error()
                results['failed'] += 1
                message_queue_status['failed'] += 1
                
                error_info = {
                    'id': user_id,
                    'reason': 'Privacy restricted',
                    'timestamp': datetime.now().isoformat()
                }
                
                results['errors'].append(f"User {user_id}: Privacy restricted")
                message_queue_status['failed_list'].append(error_info)
                
                for item in message_queue_status['queue']:
                    if item['id'] == user_id:
                        item['status'] = 'failed'
                        break
                        
            except Exception as e:
                rate_limiter.record_error()
                results['failed'] += 1
                message_queue_status['failed'] += 1
                
                error_info = {
                    'id': user_id,
                    'reason': str(e),
                    'timestamp': datetime.now().isoformat()
                }
                
                results['errors'].append(f"User {user_id}: {str(e)}")
                message_queue_status['failed_list'].append(error_info)
                
                for item in message_queue_status['queue']:
                    if item['id'] == user_id:
                        item['status'] = 'failed'
                        break
        
        # Finalize
        message_queue_status['is_running'] = False
        message_queue_status['progress_percentage'] = 100
        message_queue_status['queued'] = 0
        message_queue_status['current_contact'] = None
        
        # Add rate limiter status to results
        results['rate_limit_info'] = rate_limiter.get_status()
        message_queue_status['safety_status'] = results['rate_limit_info']['safety_level']
        
        # Save to history
        global message_history
        campaign = {
            'id': len(message_history) + 1,
            'message': message,
            'total_targets': len(user_ids),
            'sent': results['success'],
            'failed': results['failed'],
            'timestamp': datetime.now().isoformat(),
            'duration': (datetime.now() - message_queue_status['start_time']).total_seconds(),
            'delay_used': delay
        }
        message_history.append(campaign)
        
        return results
        
    except Exception as e:
        message_queue_status['is_running'] = False
        return {'error': str(e)}

@app.route('/api/rate-limit-status')
def get_rate_limit_status():
    """Get current rate limiter status"""
    try:
        status = rate_limiter.get_status()
        recommendations = rate_limiter.get_recommendations()
        
        return jsonify({
            'success': True,
            'status': status,
            'recommendations': recommendations
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/reset-rate-limiter', methods=['POST'])
def reset_rate_limiter():
    """Reset rate limiter (use carefully!)"""
    try:
        global rate_limiter
        from rate_limiter import TelegramRateLimiter
        rate_limiter = TelegramRateLimiter()
        
        return jsonify({
            'success': True,
            'message': 'Rate limiter reset successfully'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/message-queue-status')
def get_message_queue_status():
    """Get current message queue status"""
    try:
        global message_queue_status
        
        # Format start time if exists
        status = message_queue_status.copy()
        if status['start_time']:
            status['start_time'] = status['start_time'].isoformat()
        
        return jsonify({
            'success': True,
            'status': status
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/contacts/list')
def get_contacts_list():
    """Get list of Telegram contacts"""
    try:
        contacts = run_async(fetch_telegram_contacts())
        
        return jsonify({
            'success': True,
            'contacts': contacts,
            'total': len(contacts)
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

async def fetch_telegram_contacts():
    """Fetch all Telegram contacts"""
    try:
        client = await init_client()
        
        # Rate limit
        await rate_limiter.wait_if_needed('get_entity')
        
        contacts = []
        async for user in client.iter_participants(client.get_me()):
            if user.is_self:
                continue
                
            contact_data = {
                'id': user.id,
                'username': user.username or '',
                'first_name': user.first_name or '',
                'last_name': user.last_name or '',
                'phone': user.phone or '',
                'is_bot': getattr(user, 'bot', False),
                'is_verified': getattr(user, 'verified', False),
                'is_premium': getattr(user, 'premium', False),
                'status': str(user.status) if hasattr(user, 'status') else '',
                'mutual_contact': getattr(user, 'mutual_contact', False)
            }
            contacts.append(contact_data)
        
        rate_limiter.record_success()
        
        # Sort by name
        contacts.sort(key=lambda x: (x['first_name'] + ' ' + x['last_name']).strip() or str(x['id']))
        
        return contacts
        
    except Exception as e:
        rate_limiter.record_error()
        print(f"Error fetching contacts: {str(e)}")
        return []

@app.route('/api/contacts/import', methods=['POST'])
def import_contacts():
    """Import contacts from file"""
    try:
        data = request.json
        contacts_data = data.get('contacts', [])
        
        if not contacts_data:
            return jsonify({'error': 'No contacts provided'}), 400
        
        result = run_async(import_contacts_async(contacts_data))
        
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

async def import_contacts_async(contacts_data):
    """Import multiple contacts"""
    from telethon.tl.functions.contacts import ImportContactsRequest
    from telethon.tl.types import InputPhoneContact
    from telethon.errors import FloodWaitError
    
    try:
        client = await init_client()
        
        results = {
            'success': 0,
            'failed': 0,
            'errors': [],
            'imported': []
        }
        
        for contact in contacts_data:
            try:
                phone = contact.get('phone', '').strip()
                if not phone:
                    results['failed'] += 1
                    results['errors'].append(f"Contact {contact.get('name', 'Unknown')}: No phone number")
                    continue
                
                # Rate limit
                await rate_limiter.wait_if_needed('add_contact')
                
                # Create contact
                input_contact = InputPhoneContact(
                    client_id=0,
                    phone=phone,
                    first_name=contact.get('first_name', contact.get('name', 'Contact')),
                    last_name=contact.get('last_name', '')
                )
                
                result = await client(ImportContactsRequest([input_contact]))
                rate_limiter.record_success()
                
                results['success'] += 1
                results['imported'].append({
                    'name': f"{contact.get('first_name', '')} {contact.get('last_name', '')}".strip(),
                    'phone': phone
                })
                
            except FloodWaitError as e:
                await rate_limiter.handle_flood_wait(e.seconds)
                continue
            except Exception as e:
                rate_limiter.record_error()
                results['failed'] += 1
                results['errors'].append(f"Contact {contact.get('name', 'Unknown')}: {str(e)}")
        
        return results
        
    except Exception as e:
        return {'error': str(e)}

@app.route('/api/contacts/delete', methods=['POST'])
def delete_contacts():
    """Delete selected contacts"""
    try:
        data = request.json
        user_ids = data.get('user_ids', [])
        
        if not user_ids:
            return jsonify({'error': 'No user IDs provided'}), 400
        
        result = run_async(delete_contacts_async(user_ids))
        
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

async def delete_contacts_async(user_ids):
    """Delete multiple contacts"""
    from telethon.tl.functions.contacts import DeleteContactsRequest
    from telethon.errors import FloodWaitError
    
    try:
        client = await init_client()
        
        results = {
            'success': 0,
            'failed': 0,
            'errors': []
        }
        
        for user_id in user_ids:
            try:
                # Rate limit
                await rate_limiter.wait_if_needed('get_entity')
                
                user = await client.get_entity(user_id)
                await client(DeleteContactsRequest(id=[user]))
                rate_limiter.record_success()
                
                results['success'] += 1
                
            except FloodWaitError as e:
                await rate_limiter.handle_flood_wait(e.seconds)
                continue
            except Exception as e:
                rate_limiter.record_error()
                results['failed'] += 1
                results['errors'].append(f"User {user_id}: {str(e)}")
        
        return results
        
    except Exception as e:
        return {'error': str(e)}

@app.route('/api/message-templates/list')
def get_message_templates():
    """Get all message templates from database"""
    try:
        templates = db.get_all_templates()
        return jsonify({
            'success': True,
            'templates': templates
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/message-templates/save', methods=['POST'])
def save_message_template():
    """Save a message template to database"""
    try:
        data = request.json
        name = data.get('name')
        content = data.get('content')
        category = data.get('category', 'general')
        
        if not name or not content:
            return jsonify({'success': False, 'error': 'Name and content required'}), 400
        
        # Save to database
        template_id = db.save_template({
            'name': name,
            'content': content,
            'category': category
        })
        
        # Log activity
        db.log_activity('template_created', 'Template Created', f'New template: {name}')
        
        return jsonify({'success': True, 'id': template_id})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/message-templates/delete/<int:template_id>', methods=['DELETE'])
def delete_message_template(template_id):
    """Delete a message template from database"""
    try:
        success = db.delete_template(template_id)
        if success:
            db.log_activity('template_deleted', 'Template Deleted', f'Deleted template ID: {template_id}')
        return jsonify({'success': success})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/message-history/list')
def get_message_history():
    """Get message history from database"""
    try:
        history = db.get_message_history()
        return jsonify({
            'success': True,
            'history': history
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/groups')
def get_groups():
    """Get all groups from database or Telegram"""
    try:
        # Check if force refresh requested
        refresh = request.args.get('refresh', 'false').lower() == 'true'
        
        # Try to get from database first
        groups_db = db.get_all_groups()
        
        # If database has data and not forcing refresh, return immediately
        if groups_db and not refresh:
            # Convert database format to match frontend expectations
            groups = [{
                'id': g['telegram_id'],
                'name': g['title'],  # Frontend expects 'name'
                'title': g['title'],
                'username': g['username'],
                'type': g['type'],
                'is_channel': g['type'] == 'channel',  # Frontend expects 'is_channel'
                'participants_count': g['member_count'],
                'member_count': g['member_count']
            } for g in groups_db]
            
            return jsonify({
                'success': True,
                'groups': groups,
                'source': 'database'
            })
        
        # Only fetch from Telegram if database is empty or refresh requested
        print(f"[API] Fetching groups from Telegram (refresh={refresh}, db_empty={not groups_db})")
        groups = run_async(fetch_groups())
        
        return jsonify({
            'success': True,
            'groups': groups,
            'source': 'telegram'
        })
    except Exception as e:
        print(f"[API ERROR] /api/groups: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/dashboard/stats')
def get_dashboard_stats():
    """Get dashboard statistics"""
    try:
        stats = run_async(get_telegram_stats())
        
        return jsonify({
            'success': True,
            'stats': stats
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

async def get_telegram_stats():
    """Get comprehensive Telegram statistics from database and Telegram"""
    try:
        # Get groups count from database
        total_groups = len(db.get_all_groups())
        
        # Get contacts count from database
        total_contacts = db.get_contacts_count()
        
        # Get campaign stats from database
        campaigns = db.get_campaign_history(limit=1000)
        total_campaigns = len(campaigns)
        total_messages_sent = sum(c.get('sent', 0) for c in campaigns)
        total_failed = sum(c.get('failed', 0) for c in campaigns)
        
        # Calculate success rate
        total_sent = sum(c.get('sent', 0) for c in campaigns)
        success_rate = (total_sent / (total_sent + total_failed) * 100) if (total_sent + total_failed) > 0 else 0
        
        return {
            'total_groups': total_groups,
            'total_contacts': total_contacts,
            'messages_sent': total_messages_sent,
            'success_rate': round(success_rate, 1),
            'total_campaigns': total_campaigns,
            'rate_limit_status': rate_limiter.get_status()
        }
    except Exception as e:
        print(f"Error getting stats: {e}")
        return {
            'total_groups': 0,
            'total_contacts': 0,
            'messages_sent': 0,
            'success_rate': 0,
            'total_campaigns': 0
        }

@app.route('/api/dashboard/activity')
def get_dashboard_activity():
    """Get recent activity feed from database"""
    try:
        # Get activities from database
        db_activities = db.get_recent_activities(limit=10)
        
        activities = []
        for act in db_activities:
            activity_type = 'success'
            icon = 'check-circle'
            
            # Map activity types to icons and styles
            if act['type'] == 'campaign_completed':
                icon = 'paper-plane'
                activity_type = 'success'
            elif act['type'] == 'groups_sync':
                icon = 'sync'
                activity_type = 'info'
            elif act['type'] == 'template_created':
                icon = 'file-alt'
                activity_type = 'info'
            elif act['type'] == 'scraping_completed':
                icon = 'download'
                activity_type = 'success'
            elif 'warning' in act['type'] or 'error' in act['type']:
                icon = 'exclamation-triangle'
                activity_type = 'warning'
            
            activities.append({
                'type': activity_type,
                'icon': icon,
                'title': act['title'],
                'description': act['description'],
                'timestamp': act['created_at'],
                'time_ago': get_time_ago(act['created_at'])
            })
        
        # Add rate limit events
        rl_status = rate_limiter.get_status()
        if rl_status.get('flood_wait_count', 0) > 0:
            activities.insert(0, {
                'type': 'warning',
                'icon': 'exclamation-triangle',
                'title': 'Rate Limit Warning',
                'description': f"{rl_status.get('flood_wait_count')} flood waits detected",
                'timestamp': datetime.now().isoformat(),
                'time_ago': 'Recently'
            })
        
        return jsonify({
            'success': True,
            'activities': activities[:10]
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/dashboard/chart-data')
def get_chart_data():
    """Get data for activity chart from database"""
    try:
        # Get last 7 days stats from database
        stats = db.get_stats_last_n_days(7)
        
        from datetime import timedelta
        labels = []
        messages_data = []
        contacts_data = []
        
        # Generate last 7 days
        for i in range(6, -1, -1):
            date = (datetime.now() - timedelta(days=i)).date()
            labels.append(date.strftime('%a'))
            
            # Find matching stat
            day_stat = next((s for s in stats if s['date'] == str(date)), None)
            
            if day_stat:
                messages_data.append(day_stat['messages_sent'])
                contacts_data.append(day_stat['contacts_added'])
            else:
                messages_data.append(0)
                contacts_data.append(0)
        
        return jsonify({
            'success': True,
            'labels': labels,
            'datasets': {
                'messages': messages_data,
                'contacts': contacts_data
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

def get_time_ago(timestamp_str):
    """Convert timestamp to human readable time ago"""
    try:
        timestamp = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
        now = datetime.now()
        diff = now - timestamp
        
        if diff.days > 0:
            return f"{diff.days} day{'s' if diff.days > 1 else ''} ago"
        elif diff.seconds >= 3600:
            hours = diff.seconds // 3600
            return f"{hours} hour{'s' if hours > 1 else ''} ago"
        elif diff.seconds >= 60:
            minutes = diff.seconds // 60
            return f"{minutes} minute{'s' if minutes > 1 else ''} ago"
        else:
            return "Just now"
    except:
        return "Recently"

if __name__ == '__main__':
    # Create output directory
    os.makedirs('output', exist_ok=True)
    
    print("=" * 60)
    print("🚀 Starting Telegram Scraper Web App")
    print("=" * 60)
    print(f"📱 Phone: {PHONE}")
    print(f"🌐 URL: http://localhost:8080")
    print(f"🛡️  Intelligent Rate Limiting: ENABLED")
    print(f"📧 Professional Message Blasting: ENABLED")
    print("=" * 60)
    
    app.run(debug=True, host='0.0.0.0', port=8080)
