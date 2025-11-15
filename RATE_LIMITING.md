<div align="center">

# 🛡️ Intelligent Rate Limiting System

### *Protecting Your Telegram Account with Smart AI-Powered Throttling*

[![Status](https://img.shields.io/badge/status-active-success.svg)]()
[![License](https://img.shields.io/badge/license-MIT-blue.svg)]()
[![Python](https://img.shields.io/badge/python-3.7+-blue.svg)]()
[![Telegram](https://img.shields.io/badge/telegram-API-blue.svg)]()

[Features](#-core-features) • [Configuration](#%EF%B8%8F-configuration) • [Integration](#-integration) • [Monitor](#-ui-monitor) • [Best Practices](#-best-practices)

</div>

---

## 🎯 Overview

An **intelligent, self-adaptive rate limiting system** that protects your Telegram account from bans using machine learning-inspired throttling algorithms and smart request management.

> **Mission**: Zero bans, maximum efficiency, intelligent automation.

### Key Philosophy

```
Request → Monitor → Adapt → Execute → Learn → Optimize
```

The system continuously learns from Telegram's responses and adapts in real-time to maintain the perfect balance between speed and safety.

---

## ✨ Core Features

### 🎛️ **1. Adaptive Throttling Engine**

<table>
<tr>
<td width="50%">

**Dynamic Adjustment**
- 🔄 Auto-adjusts delays based on Telegram responses
- 📈 Increases after FloodWait events  
- 📉 Decreases after sustained success
- 🧠 Learns from historical patterns

</td>
<td width="50%">

```python
if flood_wait_detected:
    delay *= 2.5  # Aggressive increase
elif consecutive_success > 20:
    delay *= 0.9  # Gradual decrease
```

</td>
</tr>
</table>

### 📊 **2. Smart Session Limits**

**Multi-Layer Protection System**

| Layer | Type | Purpose |
|-------|------|----------|
| 🕐 | **Hourly Limits** | Per-action rate caps |
| 📅 | **Session Limits** | Total requests per session |
| ⏸️ | **Auto-Cooldown** | Preventive breaks |
| 🔒 | **Hard Stops** | Emergency brakes |

### 🚨 **3. FloodWait Intelligence**

```plaintext
┌─────────────────────────────────────────────────────────┐
│  FloodWait Detected → Wait Required Time + Buffer      │
│                    ↓                                    │
│  Single Event    → 30s safety buffer                   │
│  Multiple Events → Aggressive cooldown (5 min)         │
│  Persistent      → Session pause (15 min)              │
└─────────────────────────────────────────────────────────┘
```

### 🎚️ **4. Safety Level System**

<div align="center">

| Level | Status | Consecutive Success | Flood Waits | Behavior |
|:-----:|:------:|:------------------:|:-----------:|:--------:|
| 🟢 | **SAFE** | 20+ | 0 | Optimal performance |
| 🔵 | **NORMAL** | 5-19 | 0 | Standard operation |
| 🟡 | **WARNING** | Any | 1-2 | Increased caution |
| 🔴 | **DANGER** | Any | 3+ | Emergency throttling |

</div>

---

## ⚙️ Configuration

### 📊 Default Delay Matrix

<table>
<tr>
<th>Action Type</th>
<th>Base Delay</th>
<th>Hourly Limit</th>
<th>Description</th>
</tr>
<tr>
<td><code>get_entity</code></td>
<td align="center">⏱️ 1.0s</td>
<td align="center">🔢 100</td>
<td>Fetch user/group information</td>
</tr>
<tr>
<td><code>get_participants</code></td>
<td align="center">⏱️ 2.0s</td>
<td align="center">🔢 50</td>
<td>Retrieve member lists</td>
</tr>
<tr>
<td><code>add_contact</code></td>
<td align="center">⏱️ 5.0s</td>
<td align="center">🔢 20</td>
<td>Add users to contacts</td>
</tr>
<tr>
<td><code>send_message</code></td>
<td align="center">⏱️ 10.0s</td>
<td align="center">🔢 30</td>
<td>Send direct messages</td>
</tr>
</table>

### 🎯 Adjustment Factors

```python
# Safety Multipliers
SAFE_MODE      = 0.8   # 20% faster when safe
NORMAL_MODE    = 1.0   # Baseline speed  
WARNING_MODE   = 1.5   # 50% slower when warned
DANGER_MODE    = 2.5   # 150% slower in danger

# FloodWait Response
FLOOD_BUFFER   = 30    # Extra seconds after FloodWait
COOLDOWN_TIME  = 300   # 5 min cooldown after multiple waits
```

---

## 🔧 Integration

### Backend Implementation

```python
from rate_limiter import rate_limiter

async def scrape_members(group_username):
    """Example: Scraping with rate limiting"""
    
    # Wait before making request
    await rate_limiter.wait_if_needed('get_participants')
    
    try:
        # Make Telegram API call
        result = await client.get_participants(group)
        
        # Record successful request
        rate_limiter.record_success()
        return result
        
    except FloodWaitError as e:
        # Automatically handle FloodWait
        await rate_limiter.handle_flood_wait(e.seconds)
        
    except Exception as e:
        # Record other errors
        rate_limiter.record_error()
        raise
```

### Status API Endpoint

```javascript
GET /api/rate-limit-status

// Response
{
  "success": true,
  "status": {
    "in_cooldown": false,
    "cooldown_until": null,
    "flood_wait_count": 0,
    "consecutive_success": 15,
    "total_requests": 47,
    "error_count": 0,
    "safety_level": "SAFE",
    "current_delays": {
      "get_entity": 0.8,
      "send_message": 8.0
    },
    "session_usage": {
      "add_contact": "40%",
      "send_message": "25%"
    }
  },
  "recommendations": [
    "✅ System is operating safely",
    "✅ No recent flood waits",
    "✅ Safe to continue operations"
  ]
}
```

---

## 🎮 UI Monitor

### Accessing the Monitor

Navigate to **Rate Limit Monitor** in the sidebar menu.

### Dashboard Features

<table>
<tr>
<td width="50%">

**Real-Time Metrics**
- 🎯 Safety level indicator
- 📊 Current delay values
- 📈 Session usage progress
- ⚡ Request statistics
- 🎚️ Cooldown status

</td>
<td width="50%">

**Smart Recommendations**
- ✅ Safe to proceed
- ⚠️ Reduce activity
- 🚨 Stop operations
- 😴 Wait for cooldown
- 🔄 Reset suggested

</td>
</tr>
</table>

### Auto-Refresh

The monitor auto-updates every **5 seconds** to provide real-time insights.

---

## ⚡ Best Practices

### 1. **Monitor Before Acting**

```plaintext
✓ Check rate limit monitor before bulk operations
✓ Observe current safety level
✓ Follow system recommendations
✓ Plan operations during SAFE periods
```

### 2. **Start Small, Scale Gradually**

| Phase | Action | Quantity | Wait Time |
|-------|--------|----------|-----------|
| 1️⃣ | Test scrape | 1 group | 10 min |
| 2️⃣ | Add contacts | 20 users | 30 min |
| 3️⃣ | Send messages | 15 messages | 1 hour |
| 4️⃣ | Scale up | Gradual | Monitor |

### 3. **Respect Safety Levels**

<table>
<tr>
<th>Level</th>
<th>Actions Allowed</th>
<th>Restrictions</th>
</tr>
<tr>
<td>🟢 <strong>SAFE</strong></td>
<td>✅ All operations<br>✅ Bulk actions<br>✅ Normal speed</td>
<td>None - operate freely</td>
</tr>
<tr>
<td>🔵 <strong>NORMAL</strong></td>
<td>✅ Standard operations<br>⚠️ Monitor closely<br>⚠️ Avoid bulk</td>
<td>Reduced bulk operations</td>
</tr>
<tr>
<td>🟡 <strong>WARNING</strong></td>
<td>⚠️ Minimal operations<br>⚠️ Increased delays<br>❌ No bulk</td>
<td>High caution required</td>
</tr>
<tr>
<td>🔴 <strong>DANGER</strong></td>
<td>🚨 STOP everything<br>🚨 Wait 1+ hour<br>🚨 Reset system</td>
<td>Account at risk!</td>
</tr>
</table>

### 4. **Cooldown Compliance**

```plaintext
🚫 NEVER bypass cooldowns
⏰ Always wait for cooldown to expire
📊 Use time to review and plan
🎯 Resume operations carefully after cooldown
```

### 5. **Session Planning Template**

```yaml
Good Practice Session:
  ├─ 09:00 - Scrape 1 group (< 10k members)
  ├─ 09:15 - Wait & monitor (15 min break)
  ├─ 09:30 - Add 20 contacts max
  ├─ 10:00 - Wait & monitor (30 min break)
  ├─ 10:30 - Send 15 messages max
  └─ 11:00 - End session

Bad Practice Session:
  ├─ ❌ Scrape 10 groups back-to-back
  ├─ ❌ Add 100 contacts immediately
  ├─ ❌ Send 50 messages in succession
  └─ ❌ Ignore all warnings
```

---

## 🛠️ Troubleshooting

### Issue: Multiple FloodWaits

**Symptoms**:
- Repeated FloodWait errors
- Danger level alert
- Operations blocked

**Solution**:
1. ⏸️ **STOP** all operations immediately
2. 📊 Check Rate Limit Monitor
3. ⏰ Wait for automatic cooldown (5-15 min)
4. 🔄 Consider resetting rate limiter
5. 📉 Reduce operation frequency

### Issue: High Session Usage

**Symptoms**:
- Usage bars >80%
- Warning recommendations
- Slower response times

**Solution**:
1. 📊 Monitor usage percentages
2. ⏸️ Pause when approaching limits
3. ⏰ Wait for hourly reset
4. 📝 Plan smaller batches

### Issue: Persistent Cooldown

**Symptoms**:
- System in cooldown state
- All requests blocked
- Cooldown timer counting down

**Solution**:
1. ⏰ Check `cooldown_until` timestamp
2. ⏸️ **WAIT** - do not attempt to bypass
3. 📝 Review what triggered cooldown
4. 🎯 Plan more conservative approach
5. ✅ Resume after cooldown expires

---

## 📝 System Logs

The rate limiter provides detailed console logging:

```log
⏳ Rate limiting get_participants: waiting 2.1s
✅ Request successful. Consecutive success: 15
🚨 FloodWait detected! Count: 2
⏰ Waiting 60s as required by Telegram
🛡️ Adding 30s safety buffer (total: 90s)
😴 Entering cooldown for 300s until 15:45:30
🔄 Cooldown expired. System ready.
```

Monitor the console during operations for real-time insights.

---

## 🔄 Reset Functionality

### When to Reset

- 💤 After long idle period (4+ hours)
- 🛡️ After resolving multiple FloodWaits
- 🆕 When starting fresh session
- 📊 When stats appear inconsistent

### How to Reset

1. Navigate to **Rate Limit Monitor**
2. Click **"Reset Rate Limiter"** button
3. Confirm the action
4. System clears all tracking data

> ⚠️ **Warning**: Reset clears all statistics and resets delays to defaults!

---

## 📊 Monitoring Dashboard

### Real-Time Metrics Display

```plaintext
┌─────────────────────────────────────────────────────────┐
│                   SAFETY STATUS                         │
│                    🟢 SAFE                              │
├─────────────────────────────────────────────────────────┤
│  📊 Total Requests:  47                                 │
│  ✅ Successes:       45                                 │
│  ❌ Errors:          2                                  │
│  🚨 Flood Waits:     0                                  │
│  🔄 Consecutive:     15                                 │
├─────────────────────────────────────────────────────────┤
│  Current Delays:                                        │
│    • get_entity:        0.8s  (↓ optimized)           │
│    • send_message:      8.0s  (↓ optimized)           │
├─────────────────────────────────────────────────────────┤
│  Session Usage:                                         │
│    • add_contact:    [████████░░] 40%                  │
│    • send_message:   [█████░░░░░] 25%                  │
├─────────────────────────────────────────────────────────┤
│  Recommendations:                                       │
│    ✅ System operating safely                          │
│    ✅ No recent flood waits                            │
│    ✅ Safe to continue operations                      │
└─────────────────────────────────────────────────────────┘
```

---

## 🎯 Quick Reference

### DO's ✅

- ✅ Monitor rate limit status regularly
- ✅ Follow safety level recommendations
- ✅ Respect automatic cooldowns
- ✅ Start with small batches
- ✅ Plan operations strategically
- ✅ Wait between bulk operations
- ✅ Review logs for insights

### DON'Ts ❌

- ❌ Ignore flood wait warnings
- ❌ Bypass cooldown periods
- ❌ Spam rapid requests
- ❌ Ignore safety level changes
- ❌ Rush through operations
- ❌ Disable rate limiting
- ❌ Override system recommendations

---

## 📈 Success Metrics

With proper use of this system:

| Metric | Target | Typical Result |
|--------|--------|----------------|
| **Account Bans** | 0% | ✅ 0% |
| **FloodWait Events** | < 1/session | ✅ 0-1/session |
| **Success Rate** | > 95% | ✅ 98%+ |
| **Uptime** | 24/7 | ✅ Continuous |
| **Safety Level** | SAFE/NORMAL | ✅ Maintained |

---

<div align="center">

## 🛡️ Summary

**This intelligent rate limiting system dramatically reduces ban risk while maintaining optimal performance.**

### Key Takeaway

> **Work smart, not fast. Let the system protect you while you scale safely.**

---

**Made with ❤️ for safe and responsible Telegram automation**

</div>
