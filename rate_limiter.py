"""
Intelligent Rate Limiter for Telegram API
Prevents account bans through adaptive throttling and smart request management
"""

import asyncio
import time
from collections import deque
from datetime import datetime, timedelta
from typing import Dict, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TelegramRateLimiter:
    """
    Adaptive rate limiter that learns from Telegram's responses
    and automatically adjusts delays to avoid bans
    """
    
    def __init__(self):
        # Rate limit configuration (conservative defaults)
        self.delays = {
            'get_entity': 1.0,          # Getting user/group info
            'get_participants': 2.0,     # Getting members list
            'add_contact': 3.0,          # Adding contacts
            'send_message': 10.0,        # Sending messages (most dangerous)
            'get_dialogs': 1.5,          # Getting groups list
            'default': 2.0
        }
        
        # Adaptive parameters
        self.flood_wait_count = 0
        self.consecutive_success = 0
        self.last_flood_wait = None
        
        # Request tracking
        self.request_history = deque(maxlen=1000)
        self.last_request_time = {}
        
        # Session limits
        self.session_limits = {
            'add_contact': {'max_per_hour': 30, 'max_per_session': 50},
            'send_message': {'max_per_hour': 20, 'max_per_session': 30},
            'get_participants': {'max_per_hour': 100, 'max_per_session': 200}
        }
        
        # Session counters
        self.session_counters = {
            'add_contact': {'count': 0, 'start_time': datetime.now()},
            'send_message': {'count': 0, 'start_time': datetime.now()},
            'get_participants': {'count': 0, 'start_time': datetime.now()}
        }
        
        # Cooldown management
        self.in_cooldown = False
        self.cooldown_until = None
        
        # Statistics
        self.stats = {
            'total_requests': 0,
            'flood_waits': 0,
            'auto_throttles': 0,
            'cooldowns': 0,
            'errors': 0
        }
    
    async def wait_if_needed(self, action_type: str = 'default'):
        """
        Smart wait that adapts based on recent activity
        """
        # Check if in cooldown
        if self.in_cooldown:
            if self.cooldown_until and datetime.now() < self.cooldown_until:
                wait_time = (self.cooldown_until - datetime.now()).total_seconds()
                logger.warning(f"⏸️  In cooldown period. Waiting {wait_time:.0f}s...")
                await asyncio.sleep(wait_time)
            self.in_cooldown = False
            self.cooldown_until = None
        
        # Check session limits
        if not self._check_session_limit(action_type):
            logger.warning(f"⚠️  Session limit reached for {action_type}. Starting cooldown...")
            await self._start_cooldown(300)  # 5 minute cooldown
            return
        
        # Get base delay for action type
        base_delay = self.delays.get(action_type, self.delays['default'])
        
        # Apply adaptive multiplier based on recent flood waits
        delay = self._calculate_adaptive_delay(base_delay)
        
        # Check last request time
        last_time = self.last_request_time.get(action_type, 0)
        time_since_last = time.time() - last_time
        
        if time_since_last < delay:
            wait_time = delay - time_since_last
            logger.info(f"⏳ Rate limiting {action_type}: waiting {wait_time:.1f}s")
            await asyncio.sleep(wait_time)
        
        # Update tracking
        self.last_request_time[action_type] = time.time()
        self.request_history.append({
            'action': action_type,
            'timestamp': datetime.now(),
            'delay': delay
        })
        self.stats['total_requests'] += 1
    
    def _calculate_adaptive_delay(self, base_delay: float) -> float:
        """
        Calculate adaptive delay based on recent flood waits
        """
        multiplier = 1.0
        
        # Increase delay after flood waits
        if self.flood_wait_count > 0:
            multiplier = 1.5 + (self.flood_wait_count * 0.5)
            logger.info(f"📈 Adaptive throttling: {multiplier}x multiplier")
        
        # Gradually decrease multiplier after consecutive successes
        elif self.consecutive_success > 10:
            multiplier = max(0.8, 1.0 - (self.consecutive_success - 10) * 0.02)
            logger.info(f"📉 Reducing throttle: {multiplier}x multiplier")
        
        return base_delay * multiplier
    
    def _check_session_limit(self, action_type: str) -> bool:
        """
        Check if session limit is exceeded
        """
        if action_type not in self.session_limits:
            return True
        
        counter = self.session_counters[action_type]
        limits = self.session_limits[action_type]
        
        # Reset hourly counter if needed
        if datetime.now() - counter['start_time'] > timedelta(hours=1):
            counter['count'] = 0
            counter['start_time'] = datetime.now()
        
        # Check limits
        if counter['count'] >= limits['max_per_hour']:
            logger.error(f"❌ Hourly limit exceeded for {action_type}")
            return False
        
        if counter['count'] >= limits['max_per_session']:
            logger.error(f"❌ Session limit exceeded for {action_type}")
            return False
        
        counter['count'] += 1
        return True
    
    async def handle_flood_wait(self, wait_seconds: int):
        """
        Handle FloodWait error from Telegram
        """
        self.flood_wait_count += 1
        self.consecutive_success = 0
        self.last_flood_wait = datetime.now()
        self.stats['flood_waits'] += 1
        
        logger.warning(f"🚨 FloodWait detected! Count: {self.flood_wait_count}")
        logger.warning(f"⏰ Waiting {wait_seconds}s as required by Telegram")
        
        # Wait the required time
        await asyncio.sleep(wait_seconds)
        
        # Add extra buffer after flood wait
        buffer_time = min(wait_seconds * 0.5, 60)
        logger.info(f"🛡️  Adding {buffer_time}s safety buffer")
        await asyncio.sleep(buffer_time)
        
        # Start aggressive cooldown after multiple flood waits
        if self.flood_wait_count >= 3:
            logger.error(f"⚠️  Multiple flood waits! Starting 10-minute cooldown")
            await self._start_cooldown(600)
    
    async def _start_cooldown(self, duration: int):
        """
        Start a cooldown period
        """
        self.in_cooldown = True
        self.cooldown_until = datetime.now() + timedelta(seconds=duration)
        self.stats['cooldowns'] += 1
        
        logger.warning(f"😴 Entering cooldown for {duration}s until {self.cooldown_until.strftime('%H:%M:%S')}")
        await asyncio.sleep(duration)
    
    def record_success(self):
        """
        Record a successful request
        """
        self.consecutive_success += 1
        
        # Gradually reduce flood wait count after sustained success
        if self.consecutive_success >= 20:
            if self.flood_wait_count > 0:
                self.flood_wait_count -= 1
                self.consecutive_success = 0
                logger.info(f"✅ Sustained success. Reducing flood counter to {self.flood_wait_count}")
    
    def record_error(self):
        """
        Record an error
        """
        self.consecutive_success = 0
        self.stats['errors'] += 1
    
    def get_status(self) -> Dict:
        """
        Get current rate limiter status
        """
        return {
            'in_cooldown': self.in_cooldown,
            'cooldown_until': self.cooldown_until.isoformat() if self.cooldown_until else None,
            'flood_wait_count': self.flood_wait_count,
            'consecutive_success': self.consecutive_success,
            'last_flood_wait': self.last_flood_wait.isoformat() if self.last_flood_wait else None,
            'stats': self.stats.copy(),
            'current_delays': self._get_current_delays(),
            'session_usage': self._get_session_usage(),
            'safety_level': self._calculate_safety_level()
        }
    
    def _get_current_delays(self) -> Dict:
        """
        Get current effective delays for each action
        """
        return {
            action: self._calculate_adaptive_delay(delay)
            for action, delay in self.delays.items()
        }
    
    def _get_session_usage(self) -> Dict:
        """
        Get session usage statistics
        """
        usage = {}
        for action_type, counter in self.session_counters.items():
            limits = self.session_limits[action_type]
            usage[action_type] = {
                'current': counter['count'],
                'max_per_hour': limits['max_per_hour'],
                'percentage': (counter['count'] / limits['max_per_hour']) * 100
            }
        return usage
    
    def _calculate_safety_level(self) -> str:
        """
        Calculate current safety level
        """
        if self.flood_wait_count >= 3:
            return 'DANGER'
        elif self.flood_wait_count >= 1:
            return 'WARNING'
        elif self.consecutive_success >= 20:
            return 'SAFE'
        else:
            return 'NORMAL'
    
    def get_recommendations(self) -> list:
        """
        Get safety recommendations
        """
        recommendations = []
        
        if self.flood_wait_count > 0:
            recommendations.append("⚠️ Recent flood waits detected. Be cautious!")
        
        if self.in_cooldown:
            recommendations.append("⏸️ System in cooldown. Wait before resuming.")
        
        for action, usage in self._get_session_usage().items():
            if usage['percentage'] > 80:
                recommendations.append(f"📊 {action}: {usage['percentage']:.0f}% of limit used")
        
        if self._calculate_safety_level() == 'DANGER':
            recommendations.append("🚨 HIGH RISK! Stop activity and wait 1+ hour")
        elif self._calculate_safety_level() == 'WARNING':
            recommendations.append("⚠️ MEDIUM RISK! Reduce activity frequency")
        elif self._calculate_safety_level() == 'SAFE':
            recommendations.append("✅ Safe to continue with normal activity")
        
        return recommendations


# Global rate limiter instance
rate_limiter = TelegramRateLimiter()
