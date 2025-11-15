# 🔧 Troubleshooting Guide

## ❌ "Failed to fetch" Error saat Scraping

### **Penyebab Umum:**

1. **Server belum running**
2. **Telegram client belum terkoneksi**
3. **API credentials salah**
4. **Group username tidak valid**
5. **Rate limiting aktif**
6. **Network/connection issues**

---

## ✅ **Solusi yang Sudah Diterapkan:**

### **1. Better Error Handling**

```python
@app.route('/api/scrape', methods=['POST'])
def scrape():
    try:
        # Validate input
        if not group_username:
            return jsonify({'success': False, 'error': 'Group username required'}), 400
        
        # Run async with error handling
        try:
            members = run_async(get_group_members(group_username))
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500
        
        # Check results
        if members is None:
            return jsonify({'success': False, 'error': scraping_status['message']}), 500
            
    except Exception as e:
        return jsonify({'success': False, 'error': f'Server error: {str(e)}'}), 500
```

### **2. Frontend Error Logging**

```javascript
try {
    console.log('Starting scrape...');
    const response = await fetch('/api/scrape', {...});
    
    if (!response.ok) {
        throw new Error(`Server returned ${response.status}`);
    }
    
    const data = await response.json();
    console.log('Response:', data);
    
} catch (error) {
    console.error('Scrape error:', error);
    showError('Failed to scrape: ' + error.message);
}
```

### **3. Improved Async Execution**

```python
def run_async(coro):
    try:
        loop = asyncio.get_event_loop()
        if loop.is_closed():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        return loop.run_until_complete(coro)
    except Exception as e:
        print(f"[run_async ERROR] {e}")
        traceback.print_exc()
        raise
```

### **4. Client Connection Check**

```python
async def get_group_members(group_username):
    try:
        client = await init_client()
        if not client.is_connected():
            await client.connect()
    except Exception as e:
        print(f"[SCRAPE ERROR] Failed to connect: {e}")
        return None
```

---

## 🔍 **Debugging Steps:**

### **1. Check Server Logs**

```bash
# Terminal yang menjalankan python3 app.py
# Lihat output:
[SCRAPE] Starting scrape for: groupname
[SCRAPE ERROR] Connection failed: ...
```

### **2. Check Browser Console**

```javascript
// Buka Developer Tools (F12)
// Tab Console, lihat:
Starting scrape request for: groupname
Response status: 200
Response data: {success: true, ...}
```

### **3. Test API Directly**

```bash
# Test dengan curl
curl -X POST http://localhost:8080/api/scrape \
  -H "Content-Type: application/json" \
  -d '{"group_username": "testgroup"}'
```

### **4. Check Authentication**

```bash
# Test auth endpoint
curl http://localhost:8080/api/check-auth
# Should return: {"authenticated": true, "phone": "+..."}
```

---

## 🛠️ **Common Fixes:**

### **Problem 1: Server Not Running**

```bash
# Restart server
python3 app.py

# Check if running
curl http://localhost:8080/api/status
```

### **Problem 2: Not Authenticated**

```bash
# Check .env file
cat .env

# Should contain:
TELEGRAM_API_ID=your_id
TELEGRAM_API_HASH=your_hash
TELEGRAM_PHONE=+1234567890

# Delete session and re-auth
rm web_session.session*
python3 app.py
```

### **Problem 3: Invalid Group**

```python
# Group username format:
✅ "techgroup"
✅ "@techgroup"  
✅ "https://t.me/techgroup"

❌ "Tech Group" (with space)
❌ "tech group 123" (invalid chars)
```

### **Problem 4: Rate Limited**

```bash
# Check rate limiter status
curl http://localhost:8080/api/rate-limit-status

# If in cooldown, wait or reset:
# Navigate to /rate-limiter page
# Click "Reset Rate Limiter"
```

### **Problem 5: CORS Issues**

```python
# Already fixed with Flask-CORS
from flask_cors import CORS
CORS(app)
```

---

## 📊 **Error Messages & Solutions:**

| Error Message | Cause | Solution |
|---------------|-------|----------|
| "Failed to fetch" | Server not responding | Check if server running |
| "Group username required" | Empty input | Enter group username |
| "Connection failed" | Telegram auth issue | Check .env credentials |
| "No members found" | Private/empty group | Try another group |
| "Rate limited" | Too many requests | Wait for cooldown |
| "Server returned 500" | Backend error | Check server logs |

---

## 🔬 **Advanced Debugging:**

### **Enable Verbose Logging**

```python
# In app.py, add:
import logging
logging.basicConfig(level=logging.DEBUG)

# Run server
python3 app.py
```

### **Check Database**

```bash
# If using database
sqlite3 telegram_tools.db
SELECT * FROM scraping_sessions ORDER BY started_at DESC LIMIT 5;
```

### **Monitor Network**

```javascript
// In browser DevTools > Network tab
// Look for:
POST /api/scrape
Status: 200 OK
Response: {success: true, ...}
```

---

## ✅ **Verification Checklist:**

Before scraping, verify:

- [ ] Server is running (`python3 app.py`)
- [ ] No errors in terminal
- [ ] Browser console shows no errors
- [ ] `/api/check-auth` returns authenticated
- [ ] Group username is valid
- [ ] Not in rate limit cooldown
- [ ] Internet connection working

---

## 🚀 **Quick Fix Steps:**

```bash
# 1. Stop server (Ctrl+C)

# 2. Clear session
rm web_session.session*

# 3. Clear database (optional)
rm telegram_tools.db

# 4. Restart server
python3 app.py

# 5. Hard refresh browser
# Mac: Cmd+Shift+R
# Windows: Ctrl+Shift+R

# 6. Try scraping again
```

---

## 📝 **Report Issues:**

If problem persists, collect:

1. **Server logs** (terminal output)
2. **Browser console** (errors)
3. **Network tab** (failed requests)
4. **API response** (error message)
5. **Environment** (Python version, OS)

Then check:
- `.env` file configured correctly
- Telegram session valid
- Rate limiter not blocking
- Group exists and accessible

---

## 🎯 **Success Indicators:**

When scraping works:

```bash
# Server logs:
[SCRAPE] Starting scrape for: groupname
Connecting to Telegram...
Getting group info: groupname
Fetching members...
Progress: 50%
Progress: 100%
Completed! Total: 1234 members
Scraping completed: 1234 members saved

# Browser console:
Starting scrape request for: groupname
Response status: 200
Response data: {success: true, total: 1234, ...}

# Result:
✅ Files saved in output/ folder
✅ Preview shown on screen
✅ Download buttons active
```

**All errors should now be properly caught and displayed!** 🎉
