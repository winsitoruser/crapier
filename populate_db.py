#!/usr/bin/env python3
"""
Quick script to populate database with groups from Telegram
Run this once to avoid slow initial load
"""

import asyncio
import os
from dotenv import load_dotenv
from telethon import TelegramClient
import database as db

# Load environment
load_dotenv()

API_ID = int(os.getenv('TELEGRAM_API_ID'))
API_HASH = os.getenv('TELEGRAM_API_HASH')
PHONE = os.getenv('TELEGRAM_PHONE')

async def populate_groups():
    """Fetch and save all groups to database"""
    print("🔄 Initializing database...")
    db.init_database()
    
    print("📱 Connecting to Telegram...")
    client = TelegramClient('web_session', API_ID, API_HASH)
    await client.start(phone=PHONE)
    
    print("📥 Fetching groups and channels...")
    dialogs = await client.get_dialogs()
    
    groups_count = 0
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
            
            db.save_group(group_data)
            groups_count += 1
            print(f"  ✓ {dialog.title} ({group_data['type']}) - {group_data['member_count']} members")
    
    # Log activity
    db.log_activity('groups_sync', 'Initial Groups Sync', f'Populated database with {groups_count} groups')
    
    print(f"\n✅ Successfully saved {groups_count} groups to database!")
    print(f"📊 Database: telegram_tools.db")
    
    await client.disconnect()

if __name__ == '__main__':
    asyncio.run(populate_groups())
