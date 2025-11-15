<div align="center">

# 🔌 Integration Guide
## Telegram Tools - Database & API Integration

[![Database](https://img.shields.io/badge/database-SQLite-blue.svg)]()
[![API](https://img.shields.io/badge/API-Telegram-blue.svg)]()
[![Status](https://img.shields.io/badge/status-production--ready-success.svg)]()

*Complete integration between SQLite database, Telegram API, and modern web interface*

</div>

---

## 📋 Table of Contents

- [Database Schema](#-database-schema)
- [API Endpoints](#-api-endpoints-terintegrasi)
- [Data Flow](#-data-flow)
- [Database Operations](#-database-operations)
- [Usage Examples](#-usage-examples)
- [Maintenance](#-maintenance)

---

## 📊 Database Schema

### **9 Production Tables:**

<table>
<tr>
<th>Table</th>
<th>Purpose</th>
<th>Key Fields</th>
</tr>
<tr>
<td><code>groups</code></td>
<td>Telegram groups/channels</td>
<td>telegram_id, title, username, member_count</td>
</tr>
<tr>
<td><code>contacts</code></td>
<td>User contacts</td>
<td>telegram_id, username, first_name, phone</td>
</tr>
<tr>
<td><code>scraping_sessions</code></td>
<td>Scraping history</td>
<td>group_id, total_members, status</td>
</tr>
<tr>
<td><code>campaigns</code></td>
<td>Message campaigns</td>
<td>name, message, sent, failed, status</td>
</tr>
<tr>
<td><code>campaign_targets</code></td>
<td>Campaign recipients</td>
<td>campaign_id, contact_id, status</td>
</tr>
<tr>
<td><code>templates</code></td>
<td>Message templates</td>
<td>name, content, category</td>
</tr>
<tr>
<td><code>activity_log</code></td>
<td>Activity timeline</td>
<td>type, title, description</td>
</tr>
<tr>
<td><code>rate_limit_events</code></td>
<td>Rate limiting log</td>
<td>event_type, action, wait_time</td>
</tr>
<tr>
<td><code>statistics</code></td>
<td>Daily statistics</td>
<td>date, messages_sent, contacts_added</td>
</tr>
</table>

### **Detailed Schema:**

```sql
-- Groups Table
CREATE TABLE groups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    telegram_id BIGINT UNIQUE NOT NULL,
    title TEXT NOT NULL,
    username TEXT,
    type TEXT,
    member_count INTEGER DEFAULT 0,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Contacts Table
CREATE TABLE contacts (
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
);

-- Campaigns Table
CREATE TABLE campaigns (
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
);

-- Templates Table
CREATE TABLE templates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    content TEXT NOT NULL,
    category TEXT DEFAULT 'general',
    usage_count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Statistics Table
CREATE TABLE statistics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date DATE UNIQUE NOT NULL,
    messages_sent INTEGER DEFAULT 0,
    contacts_added INTEGER DEFAULT 0,
    groups_scraped INTEGER DEFAULT 0,
    flood_waits INTEGER DEFAULT 0
);
```

---

## 🔗 API Endpoints Terintegrasi

### **Complete API Reference**

#### **Dashboard APIs**

<table>
<tr>
<th>Endpoint</th>
<th>Method</th>
<th>Source</th>
<th>Returns</th>
</tr>
<tr>
<td><code>/api/dashboard/stats</code></td>
<td>GET</td>
<td>DB + Telegram</td>
<td>total_groups, total_contacts, messages_sent, success_rate</td>
</tr>
<tr>
<td><code>/api/dashboard/activity</code></td>
<td>GET</td>
<td>DB</td>
<td>Recent activities (last 10)</td>
</tr>
<tr>
<td><code>/api/dashboard/chart-data</code></td>
<td>GET</td>
<td>DB</td>
<td>7-day chart data (messages & contacts)</td>
</tr>
</table>

#### **Groups APIs**

<table>
<tr>
<th>Endpoint</th>
<th>Method</th>
<th>Source</th>
<th>Description</th>
</tr>
<tr>
<td><code>/api/groups</code></td>
<td>GET</td>
<td>DB (cached)</td>
<td>All groups from database</td>
</tr>
<tr>
<td><code>/api/groups?refresh=true</code></td>
<td>GET</td>
<td>Telegram API</td>
<td>Force fetch from Telegram & update DB</td>
</tr>
</table>

#### **Scraping APIs**

<table>
<tr>
<th>Endpoint</th>
<th>Method</th>
<th>Body</th>
<th>Returns</th>
</tr>
<tr>
<td><code>/api/scrape</code></td>
<td>POST</td>
<td><code>{group_username}</code></td>
<td>Member list + files (Excel, CSV, JSON)</td>
</tr>
<tr>
<td><code>/api/status</code></td>
<td>GET</td>
<td>-</td>
<td>Scraping progress status</td>
</tr>
</table>

#### **Templates APIs**

<table>
<tr>
<th>Endpoint</th>
<th>Method</th>
<th>Body/Params</th>
<th>Description</th>
</tr>
<tr>
<td><code>/api/message-templates/list</code></td>
<td>GET</td>
<td>-</td>
<td>All templates from DB</td>
</tr>
<tr>
<td><code>/api/message-templates/save</code></td>
<td>POST</td>
<td><code>{name, content, category}</code></td>
<td>Create new template</td>
</tr>
<tr>
<td><code>/api/message-templates/delete/:id</code></td>
<td>DELETE</td>
<td><code>:id</code></td>
<td>Delete template by ID</td>
</tr>
</table>

#### **Contacts APIs**

<table>
<tr>
<th>Endpoint</th>
<th>Method</th>
<th>Description</th>
</tr>
<tr>
<td><code>/api/contacts/list</code></td>
<td>GET</td>
<td>Get all Telegram contacts</td>
</tr>
<tr>
<td><code>/api/contacts/import</code></td>
<td>POST</td>
<td>Import contacts from file/data</td>
</tr>
<tr>
<td><code>/api/contacts/delete</code></td>
<td>POST</td>
<td>Delete selected contacts</td>
</tr>
<tr>
<td><code>/api/add-contacts</code></td>
<td>POST</td>
<td>Add users to contacts (rate limited)</td>
</tr>
</table>

#### **Campaign/Message APIs**

<table>
<tr>
<th>Endpoint</th>
<th>Method</th>
<th>Body</th>
<th>Description</th>
</tr>
<tr>
<td><code>/api/send-messages</code></td>
<td>POST</td>
<td><code>{user_ids, message, delay}</code></td>
<td>Send bulk messages</td>
</tr>
<tr>
<td><code>/api/message-history/list</code></td>
<td>GET</td>
<td>-</td>
<td>Campaign history from DB</td>
</tr>
<tr>
<td><code>/api/message-queue/status</code></td>
<td>GET</td>
<td>-</td>
<td>Real-time queue status</td>
</tr>
</table>

#### **Rate Limiter APIs**

<table>
<tr>
<th>Endpoint</th>
<th>Method</th>
<th>Returns</th>
</tr>
<tr>
<td><code>/api/rate-limit-status</code></td>
<td>GET</td>
<td>Safety level, delays, session usage</td>
</tr>
<tr>
<td><code>/api/rate-limit-reset</code></td>
<td>POST</td>
<td>Reset rate limiter state</td>
</tr>
</table>

#### **Auth APIs**

<table>
<tr>
<th>Endpoint</th>
<th>Method</th>
<th>Returns</th>
</tr>
<tr>
<td><code>/api/check-auth</code></td>
<td>GET</td>
<td>Authentication status & phone number</td>
</tr>
</table>

---

## 🔄 **Data Flow**

### **Groups Sync:**
```
User clicks "Groups" page
  ↓
Check database first
  ↓
If empty OR ?refresh=true
  ↓
Fetch from Telegram API
  ↓
Save to database
  ↓
Return to frontend
```

### **Message Campaign:**
```
User creates campaign
  ↓
Save to campaigns table
  ↓
Create campaign_targets
  ↓
Send messages (rate limited)
  ↓
Update campaign status
  ↓
Log to activity_log
  ↓
Update daily statistics
```

### **Dashboard Stats:**
```
Page loads
  ↓
Fetch /api/dashboard/stats
  ↓
Query database for counts
  ↓
Get rate limiter status
  ↓
Return aggregated data
  ↓
Auto-refresh every 30s
```

---

## 📁 **Database File**

**Location:** `telegram_tools.db`

**Created automatically** on first run.

### **View Database:**

```bash
# Using SQLite CLI
sqlite3 telegram_tools.db

# List tables
.tables

# View groups
SELECT * FROM groups;

# View recent campaigns
SELECT * FROM campaigns ORDER BY created_at DESC LIMIT 10;

# View daily stats
SELECT * FROM statistics ORDER BY date DESC;
```

---

## 🚀 **Functions Terintegrasi**

### **1. Group Management**

```python
# Save group dari Telegram
db.save_group({
    'telegram_id': dialog.id,
    'title': dialog.title,
    'username': username,
    'type': 'group',
    'member_count': count
})

# Get all groups
groups = db.get_all_groups()
```

### **2. Contact Management**

```python
# Save contact
db.save_contact({
    'telegram_id': user.id,
    'username': user.username,
    'first_name': user.first_name,
    'source_group_id': group_id
})

# Get contacts count
count = db.get_contacts_count()
```

### **3. Campaign Tracking**

```python
# Create campaign
campaign_id = db.create_campaign({
    'name': 'Campaign Name',
    'message': 'Message content',
    'total_targets': 100
})

# Update status
db.update_campaign_status(
    campaign_id, 
    status='completed',
    sent=95,
    failed=5
)
```

### **4. Activity Logging**

```python
# Log any activity
db.log_activity(
    'campaign_completed',
    'Campaign Finished',
    'Sent 100 messages successfully'
)

# Get recent activities
activities = db.get_recent_activities(limit=10)
```

### **5. Statistics Tracking**

```python
# Update daily stats
db.update_daily_stats(
    messages_sent=50,
    contacts_added=20
)

# Get last 7 days
stats = db.get_stats_last_n_days(7)
```

---

## 🎯 **Auto-Features**

### **Automatic Database Init:**
```python
# In app.py
import database as db
db.init_database()  # Creates all tables
```

### **Auto-Logging:**
- ✅ Groups sync logged
- ✅ Campaigns logged
- ✅ Templates logged
- ✅ Scraping sessions logged

### **Auto-Stats Update:**
- ✅ Daily statistics updated
- ✅ Rate limit events tracked
- ✅ Activity timeline maintained

---

## 📊 **Usage Examples**

### **Check Database Stats:**

```python
# In Python shell
import database as db

# Total groups
groups = db.get_all_groups()
print(f"Total groups: {len(groups)}")

# Total contacts
print(f"Total contacts: {db.get_contacts_count()}")

# Recent campaigns
campaigns = db.get_campaign_history(limit=5)
for c in campaigns:
    print(f"{c['name']}: {c['sent']}/{c['total_targets']}")
```

### **Manual Data Entry:**

```python
# Add a template manually
template_id = db.save_template({
    'name': 'Welcome Message',
    'content': 'Hello {first_name}!',
    'category': 'greeting'
})
```

---

## 🔧 **Maintenance**

### **Backup Database:**

```bash
# Create backup
cp telegram_tools.db telegram_tools_backup_$(date +%Y%m%d).db

# List backups
ls -lh telegram_tools_backup_*.db
```

### **Reset Database:**

```bash
# Delete database
rm telegram_tools.db

# Restart app (will recreate)
python3 app.py
```

### **View Database Size:**

```bash
ls -lh telegram_tools.db
```

---

## 🎯 **Integration Benefits**

### **Before (In-Memory):**
```
❌ Data lost on restart
❌ No historical tracking
❌ Limited analytics
❌ No persistence
```

### **After (Database):**
```
✅ Persistent storage
✅ Complete history
✅ Advanced analytics
✅ Data recovery
✅ Scalable
✅ Professional
```

---

## 📈 **Performance**

- **Fast queries** - Indexed properly
- **Small footprint** - Efficient storage
- **Auto-cleanup** - Can add retention policies
- **Concurrent safe** - SQLite transactions

---

## 🔒 **Security**

```
✓ Local storage only
✓ No cloud sync (unless you add it)
✓ .gitignore includes .db files
✓ Session data encrypted by Telethon
```

---

## 🎯 Quick Start

### **Initialize Database:**

```bash
# Database auto-creates on first run
python3 app.py
```

### **Check Database:**

```bash
# View tables
sqlite3 telegram_tools.db ".tables"

# View schema
sqlite3 telegram_tools.db ".schema groups"

# Query data
sqlite3 telegram_tools.db "SELECT COUNT(*) FROM contacts;"
```

### **Backup & Restore:**

```bash
# Backup
cp telegram_tools.db backup_$(date +%Y%m%d).db

# Restore
cp backup_20231116.db telegram_tools.db
```

---

## 🔄 Migration Guide

### **From In-Memory to Database:**

All data now persists automatically. No migration needed for new installs.

For existing users:
1. Old data in memory is lost on restart
2. Database starts fresh
3. Re-scrape groups to populate DB
4. Templates need to be recreated

---

## 📊 Analytics & Reports

### **Generate Reports:**

```python
import database as db
from datetime import datetime, timedelta

# Last 30 days activity
stats = db.get_stats_last_n_days(30)
total_messages = sum(s['messages_sent'] for s in stats)
total_contacts = sum(s['contacts_added'] for s in stats)

print(f"Last 30 days:")
print(f"Messages sent: {total_messages}")
print(f"Contacts added: {total_contacts}")

# Campaign success rate
campaigns = db.get_campaign_history(limit=100)
total_sent = sum(c['sent'] for c in campaigns)
total_failed = sum(c['failed'] for c in campaigns)
success_rate = (total_sent / (total_sent + total_failed) * 100) if total_sent + total_failed > 0 else 0

print(f"Campaign success rate: {success_rate:.1f}%")
```

---

## 🎉 Summary

### **All Systems Fully Integrated:**

| Component | Status | Database | API | UI |
|-----------|--------|----------|-----|-----|
| **Dashboard** | ✅ | Real-time stats | Integrated | Modern V2 |
| **Groups** | ✅ | Cached sync | Auto-refresh | Complete |
| **Scraping** | ✅ | Session tracking | Rate limited | Progress |
| **Contacts** | ✅ | Full tracking | CRUD ops | Management |
| **Campaigns** | ✅ | Complete history | Queue system | Analytics |
| **Templates** | ✅ | Persistent | Categories | Editor |
| **Activity** | ✅ | Timeline log | Feed API | Real-time |
| **Analytics** | ✅ | Daily stats | Charts | Dashboards |
| **Rate Limiter** | ✅ | Event log | Status API | Monitor |

### **Database Details:**

- **File:** `telegram_tools.db`
- **Size:** < 1MB (typical)
- **Tables:** 9 production tables
- **Type:** SQLite 3
- **Location:** Project root

### **Production Ready Features:**

✅ **Persistent Data** - All data saved to database  
✅ **Complete History** - Full activity tracking  
✅ **Advanced Analytics** - 7-day charts & stats  
✅ **Error Recovery** - Safe transaction handling  
✅ **Scalable** - Efficient queries with indexes  
✅ **Professional** - Enterprise-grade design  
✅ **Auto-Backup** - Easy backup/restore  
✅ **Zero Config** - Auto-creates on startup  

**System is production-ready and fully operational!** 🚀

---

<div align="center">

**Need Help?**

Check out:
- [README.md](README.md) - Main documentation
- [RATE_LIMITING.md](RATE_LIMITING.md) - Rate limiting guide
- [TROUBLESHOOTING.md](TROUBLESHOOTING.md) - Common issues
- [ASYNCIO_FIX.md](ASYNCIO_FIX.md) - Async handling

**Made with ❤️ for professional Telegram automation**

</div>
