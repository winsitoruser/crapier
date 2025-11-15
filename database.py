"""
Database Module for Telegram Tools
Handles all database operations using SQLite
"""

import sqlite3
from datetime import datetime
import json
from contextlib import contextmanager

DATABASE_PATH = 'telegram_tools.db'

@contextmanager
def get_db():
    """Context manager for database connections"""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row  # Return rows as dictionaries
    try:
        yield conn
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def init_database():
    """Initialize database with all required tables"""
    with get_db() as conn:
        cursor = conn.cursor()
        
        # Groups table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS groups (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id BIGINT UNIQUE,
                title TEXT NOT NULL,
                username TEXT,
                type TEXT,
                member_count INTEGER DEFAULT 0,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Contacts table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS contacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id BIGINT UNIQUE NOT NULL,
                username TEXT,
                first_name TEXT,
                last_name TEXT,
                phone TEXT,
                bio TEXT,
                is_bot BOOLEAN DEFAULT 0,
                is_premium BOOLEAN DEFAULT 0,
                status TEXT,
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                source_group_id INTEGER,
                FOREIGN KEY (source_group_id) REFERENCES groups(id)
            )
        ''')
        
        # Scraping sessions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS scraping_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                group_id INTEGER NOT NULL,
                total_members INTEGER DEFAULT 0,
                scraped_members INTEGER DEFAULT 0,
                status TEXT DEFAULT 'pending',
                started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP,
                error_message TEXT,
                FOREIGN KEY (group_id) REFERENCES groups(id)
            )
        ''')
        
        # Message campaigns table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS campaigns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                message TEXT NOT NULL,
                total_targets INTEGER DEFAULT 0,
                sent INTEGER DEFAULT 0,
                failed INTEGER DEFAULT 0,
                status TEXT DEFAULT 'pending',
                delay_seconds INTEGER DEFAULT 15,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                started_at TIMESTAMP,
                completed_at TIMESTAMP
            )
        ''')
        
        # Campaign targets table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS campaign_targets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                campaign_id INTEGER NOT NULL,
                contact_id INTEGER NOT NULL,
                status TEXT DEFAULT 'pending',
                sent_at TIMESTAMP,
                error_message TEXT,
                FOREIGN KEY (campaign_id) REFERENCES campaigns(id),
                FOREIGN KEY (contact_id) REFERENCES contacts(id)
            )
        ''')
        
        # Message templates table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS templates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                content TEXT NOT NULL,
                category TEXT DEFAULT 'general',
                usage_count INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Activity log table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS activity_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT NOT NULL,
                title TEXT NOT NULL,
                description TEXT,
                metadata TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Rate limit events table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS rate_limit_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL,
                action TEXT,
                wait_time INTEGER,
                metadata TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Statistics table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS statistics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date DATE UNIQUE NOT NULL,
                messages_sent INTEGER DEFAULT 0,
                contacts_added INTEGER DEFAULT 0,
                groups_scraped INTEGER DEFAULT 0,
                flood_waits INTEGER DEFAULT 0
            )
        ''')
        
        print("✅ Database initialized successfully")

# === GROUP OPERATIONS ===

def save_group(group_data):
    """Save or update a group"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO groups (telegram_id, title, username, type, member_count, description, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(telegram_id) DO UPDATE SET
                title = excluded.title,
                username = excluded.username,
                member_count = excluded.member_count,
                description = excluded.description,
                updated_at = CURRENT_TIMESTAMP
        ''', (
            group_data['telegram_id'],
            group_data['title'],
            group_data.get('username'),
            group_data.get('type', 'group'),
            group_data.get('member_count', 0),
            group_data.get('description')
        ))
        return cursor.lastrowid

def get_all_groups():
    """Get all groups from database"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM groups ORDER BY updated_at DESC')
        return [dict(row) for row in cursor.fetchall()]

def get_group_by_id(group_id):
    """Get group by database ID"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM groups WHERE id = ?', (group_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

# === CONTACT OPERATIONS ===

def save_contact(contact_data):
    """Save or update a contact"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO contacts (
                telegram_id, username, first_name, last_name, phone, 
                bio, is_bot, is_premium, status, source_group_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(telegram_id) DO UPDATE SET
                username = excluded.username,
                first_name = excluded.first_name,
                last_name = excluded.last_name,
                phone = excluded.phone,
                bio = excluded.bio,
                is_premium = excluded.is_premium,
                status = excluded.status
        ''', (
            contact_data['telegram_id'],
            contact_data.get('username'),
            contact_data.get('first_name'),
            contact_data.get('last_name'),
            contact_data.get('phone'),
            contact_data.get('bio'),
            contact_data.get('is_bot', False),
            contact_data.get('is_premium', False),
            contact_data.get('status'),
            contact_data.get('source_group_id')
        ))
        return cursor.lastrowid

def get_all_contacts(limit=None, offset=0):
    """Get all contacts"""
    with get_db() as conn:
        cursor = conn.cursor()
        query = 'SELECT * FROM contacts ORDER BY added_at DESC'
        if limit:
            query += f' LIMIT {limit} OFFSET {offset}'
        cursor.execute(query)
        return [dict(row) for row in cursor.fetchall()]

def get_contacts_count():
    """Get total contacts count"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) as count FROM contacts')
        return cursor.fetchone()['count']

# === CAMPAIGN OPERATIONS ===

def create_campaign(campaign_data):
    """Create a new message campaign"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO campaigns (name, message, total_targets, delay_seconds)
            VALUES (?, ?, ?, ?)
        ''', (
            campaign_data.get('name', 'Untitled Campaign'),
            campaign_data['message'],
            campaign_data['total_targets'],
            campaign_data.get('delay_seconds', 15)
        ))
        return cursor.lastrowid

def update_campaign_status(campaign_id, status, sent=None, failed=None):
    """Update campaign status and counts"""
    with get_db() as conn:
        cursor = conn.cursor()
        if sent is not None and failed is not None:
            cursor.execute('''
                UPDATE campaigns 
                SET status = ?, sent = ?, failed = ?,
                    completed_at = CASE WHEN ? = 'completed' THEN CURRENT_TIMESTAMP ELSE completed_at END
                WHERE id = ?
            ''', (status, sent, failed, status, campaign_id))
        else:
            cursor.execute('''
                UPDATE campaigns SET status = ?,
                    started_at = CASE WHEN ? = 'running' THEN CURRENT_TIMESTAMP ELSE started_at END
                WHERE id = ?
            ''', (status, status, campaign_id))

def get_campaign_history(limit=50):
    """Get campaign history"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM campaigns 
            ORDER BY created_at DESC 
            LIMIT ?
        ''', (limit,))
        return [dict(row) for row in cursor.fetchall()]

def get_message_history(limit=50):
    """Get message/campaign history (alias for get_campaign_history)"""
    return get_campaign_history(limit)

# === TEMPLATE OPERATIONS ===

def save_template(template_data):
    """Save a message template"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO templates (name, content, category)
            VALUES (?, ?, ?)
        ''', (
            template_data['name'],
            template_data['content'],
            template_data.get('category', 'general')
        ))
        return cursor.lastrowid

def get_all_templates():
    """Get all templates"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM templates ORDER BY created_at DESC')
        return [dict(row) for row in cursor.fetchall()]

def delete_template(template_id):
    """Delete a template"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('DELETE FROM templates WHERE id = ?', (template_id,))
        return cursor.rowcount > 0

# === ACTIVITY LOG ===

def log_activity(activity_type, title, description, metadata=None):
    """Log an activity"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO activity_log (type, title, description, metadata)
            VALUES (?, ?, ?, ?)
        ''', (activity_type, title, description, json.dumps(metadata) if metadata else None))
        return cursor.lastrowid

def get_recent_activities(limit=20):
    """Get recent activities"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM activity_log 
            ORDER BY created_at DESC 
            LIMIT ?
        ''', (limit,))
        activities = []
        for row in cursor.fetchall():
            activity = dict(row)
            if activity['metadata']:
                activity['metadata'] = json.loads(activity['metadata'])
            activities.append(activity)
        return activities

# === STATISTICS ===

def update_daily_stats(date=None, **kwargs):
    """Update daily statistics"""
    if date is None:
        date = datetime.now().date()
    
    with get_db() as conn:
        cursor = conn.cursor()
        
        # Get or create today's stats
        cursor.execute('SELECT * FROM statistics WHERE date = ?', (date,))
        existing = cursor.fetchone()
        
        if existing:
            # Update existing
            updates = []
            values = []
            for key, value in kwargs.items():
                updates.append(f"{key} = {key} + ?")
                values.append(value)
            
            if updates:
                query = f"UPDATE statistics SET {', '.join(updates)} WHERE date = ?"
                values.append(date)
                cursor.execute(query, values)
        else:
            # Insert new
            cursor.execute('''
                INSERT INTO statistics (date, messages_sent, contacts_added, groups_scraped, flood_waits)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                date,
                kwargs.get('messages_sent', 0),
                kwargs.get('contacts_added', 0),
                kwargs.get('groups_scraped', 0),
                kwargs.get('flood_waits', 0)
            ))

def get_stats_last_n_days(days=7):
    """Get statistics for last N days"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM statistics 
            WHERE date >= date('now', '-{} days')
            ORDER BY date ASC
        '''.format(days))
        return [dict(row) for row in cursor.fetchall()]

# === RATE LIMIT EVENTS ===

def log_rate_limit_event(event_type, action=None, wait_time=None, metadata=None):
    """Log a rate limit event"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO rate_limit_events (event_type, action, wait_time, metadata)
            VALUES (?, ?, ?, ?)
        ''', (event_type, action, wait_time, json.dumps(metadata) if metadata else None))
        
        # Update daily stats for flood waits
        if event_type == 'flood_wait':
            update_daily_stats(flood_waits=1)

# Initialize database on import
init_database()
