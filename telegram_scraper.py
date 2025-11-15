"""
Telegram Group Member Scraper
Mengambil semua member dan subscriber dari grup Telegram
"""

import os
import asyncio
from telethon import TelegramClient
from telethon.tl.functions.channels import GetParticipantsRequest
from telethon.tl.types import ChannelParticipantsSearch
from telethon.errors import FloodWaitError
import pandas as pd
from datetime import datetime
from dotenv import load_dotenv
import json

# Load environment variables
load_dotenv()

# Telegram API credentials (dapatkan dari https://my.telegram.org)
API_ID = os.getenv('TELEGRAM_API_ID')
API_HASH = os.getenv('TELEGRAM_API_HASH')
PHONE = os.getenv('TELEGRAM_PHONE')

class TelegramScraper:
    def __init__(self, api_id, api_hash, phone):
        self.api_id = api_id
        self.api_hash = api_hash
        self.phone = phone
        self.client = None
        
    async def connect(self):
        """Koneksi ke Telegram"""
        self.client = TelegramClient('session_name', self.api_id, self.api_hash)
        await self.client.start(phone=self.phone)
        print("✓ Berhasil terhubung ke Telegram")
        
    async def get_group_members(self, group_username):
        """
        Mengambil semua member dari grup Telegram
        
        Args:
            group_username: Username grup (tanpa @) atau link grup
        
        Returns:
            List of dictionaries berisi data member
        """
        try:
            # Get group entity
            group = await self.client.get_entity(group_username)
            print(f"\n📊 Mengambil data dari: {group.title}")
            print(f"📍 Total members: {group.participants_count if hasattr(group, 'participants_count') else 'Unknown'}")
            
            all_participants = []
            offset = 0
            limit = 100
            
            while True:
                try:
                    participants = await self.client(GetParticipantsRequest(
                        channel=group,
                        filter=ChannelParticipantsSearch(''),
                        offset=offset,
                        limit=limit,
                        hash=0
                    ))
                    
                    if not participants.users:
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
                    print(f"⏳ Berhasil mengambil {len(all_participants)} members...")
                    
                    # Delay untuk menghindari flood
                    await asyncio.sleep(1)
                    
                except FloodWaitError as e:
                    print(f"⚠️ FloodWait: Menunggu {e.seconds} detik...")
                    await asyncio.sleep(e.seconds)
                    continue
                except Exception as e:
                    print(f"❌ Error: {str(e)}")
                    break
            
            print(f"✅ Total members berhasil diambil: {len(all_participants)}")
            return all_participants
            
        except Exception as e:
            print(f"❌ Error mengambil member grup: {str(e)}")
            return []
    
    async def save_to_excel(self, data, filename=None):
        """Simpan data ke file Excel"""
        if not filename:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'telegram_members_{timestamp}.xlsx'
        
        df = pd.DataFrame(data)
        df.to_excel(filename, index=False, engine='openpyxl')
        print(f"💾 Data tersimpan di: {filename}")
        
    async def save_to_csv(self, data, filename=None):
        """Simpan data ke file CSV"""
        if not filename:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'telegram_members_{timestamp}.csv'
        
        df = pd.DataFrame(data)
        df.to_csv(filename, index=False, encoding='utf-8-sig')
        print(f"💾 Data tersimpan di: {filename}")
        
    async def save_to_json(self, data, filename=None):
        """Simpan data ke file JSON"""
        if not filename:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'telegram_members_{timestamp}.json'
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"💾 Data tersimpan di: {filename}")
    
    async def get_group_info(self, group_username):
        """Mengambil informasi detail tentang grup"""
        try:
            group = await self.client.get_entity(group_username)
            
            info = {
                'id': group.id,
                'title': group.title,
                'username': group.username if hasattr(group, 'username') else '',
                'members_count': group.participants_count if hasattr(group, 'participants_count') else 0,
                'description': group.about if hasattr(group, 'about') else '',
                'is_megagroup': group.megagroup if hasattr(group, 'megagroup') else False,
                'is_broadcast': group.broadcast if hasattr(group, 'broadcast') else False,
            }
            
            print("\n📋 Informasi Grup:")
            for key, value in info.items():
                print(f"   {key}: {value}")
            
            return info
        except Exception as e:
            print(f"❌ Error mengambil info grup: {str(e)}")
            return None
    
    async def disconnect(self):
        """Disconnect dari Telegram"""
        if self.client:
            await self.client.disconnect()
            print("\n✓ Disconnected dari Telegram")


async def main():
    """Fungsi utama"""
    print("=" * 60)
    print("🤖 TELEGRAM GROUP MEMBER SCRAPER")
    print("=" * 60)
    
    # Validasi credentials
    if not API_ID or not API_HASH or not PHONE:
        print("\n❌ ERROR: API credentials tidak ditemukan!")
        print("\n📝 Langkah-langkah setup:")
        print("1. Buat file .env di folder project")
        print("2. Dapatkan API_ID dan API_HASH dari https://my.telegram.org")
        print("3. Tambahkan ke .env:")
        print("   TELEGRAM_API_ID=your_api_id")
        print("   TELEGRAM_API_HASH=your_api_hash")
        print("   TELEGRAM_PHONE=+6281234567890")
        return
    
    # Inisialisasi scraper
    scraper = TelegramScraper(API_ID, API_HASH, PHONE)
    
    try:
        # Koneksi ke Telegram
        await scraper.connect()
        
        # Input nama grup
        print("\n📝 Masukkan username grup atau channel:")
        print("   Contoh: python_indonesia atau https://t.me/python_indonesia")
        group_username = input("   Grup: ").strip()
        
        if not group_username:
            print("❌ Nama grup tidak boleh kosong!")
            return
        
        # Bersihkan input
        if group_username.startswith('https://t.me/'):
            group_username = group_username.replace('https://t.me/', '')
        if group_username.startswith('@'):
            group_username = group_username[1:]
        
        # Ambil info grup
        await scraper.get_group_info(group_username)
        
        # Ambil semua member
        print("\n⏳ Memulai scraping members...")
        members = await scraper.get_group_members(group_username)
        
        if members:
            # Pilihan format export
            print("\n💾 Pilih format export:")
            print("   1. Excel (.xlsx)")
            print("   2. CSV (.csv)")
            print("   3. JSON (.json)")
            print("   4. Semua format")
            
            choice = input("\n   Pilihan (1-4): ").strip()
            
            if choice == '1':
                await scraper.save_to_excel(members)
            elif choice == '2':
                await scraper.save_to_csv(members)
            elif choice == '3':
                await scraper.save_to_json(members)
            elif choice == '4':
                await scraper.save_to_excel(members)
                await scraper.save_to_csv(members)
                await scraper.save_to_json(members)
            else:
                print("⚠️ Pilihan tidak valid. Menyimpan ke Excel...")
                await scraper.save_to_excel(members)
            
            # Tampilkan preview data
            print("\n📊 Preview 5 member pertama:")
            df = pd.DataFrame(members[:5])
            print(df.to_string())
        else:
            print("\n⚠️ Tidak ada member yang berhasil diambil")
        
    except KeyboardInterrupt:
        print("\n\n⚠️ Proses dibatalkan oleh user")
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
    finally:
        await scraper.disconnect()
    
    print("\n" + "=" * 60)
    print("✅ SELESAI")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
