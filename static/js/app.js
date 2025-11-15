// Global variables
let downloadFiles = {};
let statusInterval = null;
let allGroups = [];

// Check authentication on load
document.addEventListener('DOMContentLoaded', function() {
    // Check auth if auth status element exists
    const authStatus = document.getElementById('authStatus');
    if (authStatus) {
        checkAuth();
    }
    
    // Load groups if on groups page
    const groupsGrid = document.getElementById('groupsGrid');
    if (groupsGrid) {
        loadGroups();
    }
    
    // Setup form submission if on scraper page
    const scrapeForm = document.getElementById('scrapeForm');
    if (scrapeForm) {
        scrapeForm.addEventListener('submit', handleSubmit);
        
        // Check if group was selected from groups page
        const selectedGroup = sessionStorage.getItem('selectedGroup');
        if (selectedGroup) {
            document.getElementById('groupUsername').value = selectedGroup;
            sessionStorage.removeItem('selectedGroup');
            console.log('Loaded group from session:', selectedGroup);
        }
    }
});

// Check authentication status
async function checkAuth() {
    const authStatus = document.getElementById('authStatus');
    
    try {
        const response = await fetch('/api/check-auth');
        const data = await response.json();
        
        if (data.authenticated) {
            authStatus.className = 'auth-status authenticated';
            authStatus.innerHTML = `
                <i class="fas fa-check-circle"></i>
                <span>Authenticated: ${data.phone}</span>
            `;
        } else {
            authStatus.className = 'auth-status not-authenticated';
            authStatus.innerHTML = `
                <i class="fas fa-exclamation-circle"></i>
                <span>Not Authenticated</span>
            `;
            showError(data.message || 'Please configure your API credentials in .env file');
        }
    } catch (error) {
        authStatus.className = 'auth-status not-authenticated';
        authStatus.innerHTML = `
            <i class="fas fa-times-circle"></i>
            <span>Error</span>
        `;
        showError('Failed to check authentication: ' + error.message);
    }
}

// Handle form submission
async function handleSubmit(e) {
    e.preventDefault();
    
    const groupUsername = document.getElementById('groupUsername').value;
    const maxMembersInput = document.getElementById('maxMembers');
    const maxMembers = maxMembersInput && maxMembersInput.value ? parseInt(maxMembersInput.value) : null;
    const scrapeBtn = document.getElementById('scrapeBtn');
    
    if (!groupUsername) {
        showError('Please enter a group username');
        return;
    }
    
    // Hide previous results
    hideResults();
    hideError();
    
    // Show progress
    const progressCard = document.getElementById('progressCard');
    progressCard.style.display = 'block';
    
    // Disable button
    scrapeBtn.disabled = true;
    scrapeBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Scraping...';
    
    // Start progress monitoring
    startStatusPolling();
    
    try {
        console.log('Starting scrape request for:', groupUsername);
        
        const requestBody = { group_username: groupUsername };
        if (maxMembers) {
            requestBody.max_members = maxMembers;
        }
        
        const response = await fetch('/api/scrape', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(requestBody)
        });
        
        console.log('Response status:', response.status);
        
        if (!response.ok) {
            const errorText = await response.text();
            console.error('Error response:', errorText);
            throw new Error(`Server returned ${response.status}: ${errorText}`);
        }
        
        const data = await response.json();
        console.log('Response data:', data);
        
        if (data.success) {
            stopStatusPolling();
            downloadFiles = data.files;
            showResults(data);
        } else {
            stopStatusPolling();
            showError(data.error || 'Scraping failed');
        }
    } catch (error) {
        console.error('Scrape error:', error);
        stopStatusPolling();
        hideProgress();
        
        let errorMessage = 'Failed to scrape: ';
        if (error.message.includes('Failed to fetch')) {
            errorMessage += 'Cannot connect to server. Please check if the server is running.';
        } else {
            errorMessage += error.message;
        }
        
        showError(errorMessage);
    } finally {
        // Re-enable button
        scrapeBtn.disabled = false;
        scrapeBtn.innerHTML = '<i class="fas fa-download"></i> Start Scraping';
    }
}

// Start polling scraping status
function startStatusPolling() {
    statusInterval = setInterval(async () => {
        try {
            const response = await fetch('/api/status');
            const status = await response.json();
            
            updateProgress(status);
        } catch (error) {
            console.error('Failed to fetch status:', error);
        }
    }, 1000); // Poll every second
}

// Stop polling
function stopStatusPolling() {
    if (statusInterval) {
        clearInterval(statusInterval);
        statusInterval = null;
    }
}

// Update progress display
function updateProgress(status) {
    const progressText = document.getElementById('progressText');
    const progressPercent = document.getElementById('progressPercent');
    const progressFill = document.getElementById('progressFill');
    const currentCount = document.getElementById('currentCount');
    const totalCount = document.getElementById('totalCount');
    
    if (progressText) progressText.textContent = status.message || 'Processing...';
    if (progressPercent) progressPercent.textContent = (status.progress || 0) + '%';
    if (progressFill) progressFill.style.width = (status.progress || 0) + '%';
    if (currentCount) currentCount.textContent = (status.current || 0).toLocaleString();
    if (totalCount) totalCount.textContent = (status.total || 0).toLocaleString();
}

// Show progress card
function showProgress() {
    const progressCard = document.getElementById('progressCard');
    if (progressCard) {
        progressCard.style.display = 'block';
        updateProgress({
            message: 'Starting...',
            progress: 0,
            current: 0,
            total: 0
        });
    }
}

// Hide progress card
function hideProgress() {
    const progressCard = document.getElementById('progressCard');
    if (progressCard) progressCard.style.display = 'none';
}

// Show results
function showResults(data) {
    document.getElementById('resultsCard').style.display = 'block';
    document.getElementById('resultTotal').textContent = data.total.toLocaleString();
    
    // Populate preview table
    const previewBody = document.getElementById('previewBody');
    previewBody.innerHTML = '';
    
    data.preview.forEach(member => {
        const row = document.createElement('tr');
        
        const fullName = [member.first_name, member.last_name]
            .filter(n => n)
            .join(' ') || '-';
        
        let badges = '';
        if (member.is_premium) {
            badges += '<span class="badge badge-premium">Premium</span> ';
        }
        if (member.is_verified) {
            badges += '<span class="badge badge-verified">Verified</span> ';
        }
        if (member.is_bot) {
            badges += '<span class="badge badge-bot">Bot</span>';
        }
        
        row.innerHTML = `
            <td>${member.id}</td>
            <td>${member.username ? '@' + member.username : '-'}</td>
            <td>${fullName} ${badges}</td>
            <td>${member.phone || '-'}</td>
            <td>${formatStatus(member.status)}</td>
        `;
        
        previewBody.appendChild(row);
    });
}

// Hide results
function hideResults() {
    const resultsCard = document.getElementById('resultsCard');
    if (resultsCard) resultsCard.style.display = 'none';
}

// Show error
function showError(message) {
    const errorCard = document.getElementById('errorCard');
    const errorText = document.getElementById('errorText');
    
    if (errorCard) errorCard.style.display = 'block';
    if (errorText) errorText.textContent = message;
    
    console.error('Error:', message);
}

// Hide error
function hideError() {
    const errorCard = document.getElementById('errorCard');
    if (errorCard) errorCard.style.display = 'none';
}

// Download file
function downloadFile(fileType) {
    const filePath = downloadFiles[fileType];
    
    if (!filePath) {
        alert('File not found');
        return;
    }
    
    const filename = filePath.split('/').pop();
    window.location.href = `/api/download/${fileType}/${filename}`;
}

// Reset form
function resetForm() {
    hideError();
    hideResults();
    hideProgress();
    document.getElementById('groupUsername').value = '';
    document.getElementById('groupUsername').focus();
}

// Format status string
function formatStatus(status) {
    if (!status) return '-';
    
    const statusMap = {
        'UserStatusOnline': '🟢 Online',
        'UserStatusOffline': '⚫ Offline',
        'UserStatusRecently': '🟡 Recently',
        'UserStatusLastWeek': '🟠 Last Week',
        'UserStatusLastMonth': '🔴 Last Month'
    };
    
    for (const [key, value] of Object.entries(statusMap)) {
        if (status.includes(key)) {
            return value;
        }
    }
    
    return status;
}

// Handle keyboard shortcuts
document.addEventListener('keydown', function(e) {
    // Ctrl/Cmd + Enter to submit
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
        const form = document.getElementById('scrapeForm');
        if (form.style.display !== 'none') {
            form.dispatchEvent(new Event('submit'));
        }
    }
});

// ============ GROUPS FUNCTIONS ============

// Load groups from API
async function loadGroups(forceRefresh = false) {
    const loadingEl = document.getElementById('groupsLoading');
    const errorEl = document.getElementById('groupsError');
    const listEl = document.getElementById('groupsList');
    
    // Show loading
    loadingEl.style.display = 'flex';
    errorEl.style.display = 'none';
    listEl.style.display = 'none';
    
    // Update loading message
    const loadingText = loadingEl.querySelector('p');
    if (loadingText) {
        loadingText.textContent = forceRefresh ? 'Syncing from Telegram...' : 'Loading groups...';
    }
    
    try {
        const url = forceRefresh ? '/api/groups?refresh=true' : '/api/groups';
        console.log(`Fetching groups from: ${url}`);
        
        const response = await fetch(url);
        const data = await response.json();
        
        if (data.success) {
            allGroups = data.groups;
            displayGroups(allGroups);
            
            // Hide loading, show list
            loadingEl.style.display = 'none';
            listEl.style.display = 'block';
            
            // Update count with source info
            const countEl = document.getElementById('groupsTotal');
            if (countEl) {
                countEl.textContent = allGroups.length;
            }
            
            console.log(`Loaded ${allGroups.length} groups from ${data.source || 'unknown'}`);
            
            // Show toast if refreshed from Telegram
            if (data.source === 'telegram' && forceRefresh) {
                showToast('Groups synced from Telegram!', 'success');
            }
        } else {
            throw new Error(data.error || 'Failed to load groups');
        }
    } catch (error) {
        console.error('Error loading groups:', error);
        loadingEl.style.display = 'none';
        errorEl.style.display = 'flex';
        document.getElementById('groupsErrorText').textContent = error.message;
    }
}

// Helper function to show toast notifications
function showToast(message, type = 'info') {
    // Simple toast implementation
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.style.cssText = 'position:fixed;top:20px;right:20px;background:#28a745;color:white;padding:15px 20px;border-radius:8px;box-shadow:0 4px 12px rgba(0,0,0,0.15);z-index:9999;animation:slideIn 0.3s ease;';
    toast.textContent = message;
    document.body.appendChild(toast);
    
    setTimeout(() => {
        toast.style.animation = 'slideOut 0.3s ease';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

// Display groups in grid
function displayGroups(groups) {
    const gridEl = document.getElementById('groupsGrid');
    gridEl.innerHTML = '';
    
    if (groups.length === 0) {
        gridEl.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-inbox"></i>
                <p>No groups or channels found</p>
                <small>Join some Telegram groups first</small>
            </div>
        `;
        return;
    }
    
    groups.forEach(group => {
        const groupCard = createGroupCard(group);
        gridEl.appendChild(groupCard);
    });
}

// Create group card element
function createGroupCard(group) {
    const card = document.createElement('div');
    card.className = 'group-card';
    card.setAttribute('data-name', group.name.toLowerCase());
    
    const typeIcon = group.is_channel ? 'fa-bullhorn' : 'fa-users';
    const typeLabel = group.is_channel ? 'Channel' : 'Group';
    const memberLabel = group.is_channel ? 'subscribers' : 'members';
    
    card.innerHTML = `
        <div class="group-header">
            <div class="group-icon">
                <i class="fas ${typeIcon}"></i>
            </div>
            <div class="group-info">
                <h3 class="group-name">${escapeHtml(group.name)}</h3>
                <span class="group-type">${typeLabel}</span>
            </div>
        </div>
        
        <div class="group-stats">
            <div class="stat">
                <i class="fas fa-user-friends"></i>
                <span>${formatNumber(group.members_count)} ${memberLabel}</span>
            </div>
            ${group.username ? `
                <div class="stat">
                    <i class="fas fa-at"></i>
                    <span>@${group.username}</span>
                </div>
            ` : ''}
            ${group.unread_count > 0 ? `
                <div class="stat unread">
                    <i class="fas fa-envelope"></i>
                    <span>${formatNumber(group.unread_count)} unread</span>
                </div>
            ` : ''}
        </div>
        
        <button class="btn btn-primary btn-scrape-group" onclick="scrapeGroup('${group.username || group.id}', '${escapeHtml(group.name)}')">
            <i class="fas fa-download"></i>
            Scrape This Group
        </button>
    `;
    
    return card;
}

// Scrape selected group
function scrapeGroup(identifier, name) {
    // Store in sessionStorage and redirect
    sessionStorage.setItem('selectedGroup', identifier);
    window.location.href = '/scraper';
}

// Auto-fill on scraper page if coming from groups
document.addEventListener('DOMContentLoaded', function() {
    const selectedGroup = sessionStorage.getItem('selectedGroup');
    const groupInput = document.getElementById('groupUsername');
    
    if (selectedGroup && groupInput) {
        groupInput.value = selectedGroup;
        sessionStorage.removeItem('selectedGroup');
        groupInput.focus();
    }
});

// Filter groups by search
function filterGroups() {
    const searchTerm = document.getElementById('groupsSearch').value.toLowerCase();
    
    if (searchTerm === '') {
        displayGroups(allGroups);
        return;
    }
    
    const filtered = allGroups.filter(group => {
        const nameMatch = group.name.toLowerCase().includes(searchTerm);
        const usernameMatch = group.username && group.username.toLowerCase().includes(searchTerm);
        return nameMatch || usernameMatch;
    });
    
    displayGroups(filtered);
}

// Helper: Format numbers with commas
function formatNumber(num) {
    if (!num) return '0';
    return num.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ',');
}

// Helper: Escape HTML
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ============ CONTACT MANAGER FUNCTIONS ============

function showContactManager() {
    document.getElementById('contactManagerModal').style.display = 'flex';
    document.getElementById('contactProgress').style.display = 'none';
    document.getElementById('contactResults').style.display = 'none';
}

function closeContactManager() {
    document.getElementById('contactManagerModal').style.display = 'none';
    document.getElementById('contactUserIds').value = '';
}

async function startAddContacts() {
    const userIdsText = document.getElementById('contactUserIds').value.trim();
    
    if (!userIdsText) {
        alert('Please enter user IDs');
        return;
    }
    
    // Parse user IDs
    let userIds = [];
    if (userIdsText.includes(',')) {
        userIds = userIdsText.split(',').map(id => id.trim()).filter(id => id);
    } else {
        userIds = userIdsText.split('\n').map(id => id.trim()).filter(id => id);
    }
    
    if (userIds.length === 0) {
        alert('No valid user IDs found');
        return;
    }
    
    if (!confirm(`Add ${userIds.length} users to contacts?\n\nThis may take a while and could trigger rate limits.`)) {
        return;
    }
    
    // Show progress
    document.getElementById('contactProgress').style.display = 'block';
    document.getElementById('contactResults').style.display = 'none';
    document.getElementById('contactStatus').textContent = 'Adding contacts...';
    
    try {
        const response = await fetch('/api/add-contacts', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                user_ids: userIds
            })
        });
        
        const data = await response.json();
        
        if (data.error) {
            throw new Error(data.error);
        }
        
        // Show results
        document.getElementById('contactProgress').style.display = 'none';
        document.getElementById('contactResults').style.display = 'block';
        document.getElementById('contactSuccess').textContent = data.success;
        document.getElementById('contactFailed').textContent = data.failed;
        
        // Show errors
        const errorsEl = document.getElementById('contactErrors');
        if (data.errors && data.errors.length > 0) {
            errorsEl.innerHTML = '<h5>Errors:</h5>' + 
                data.errors.map(err => `<p class="error-item">⚠️ ${err}</p>`).join('');
        } else {
            errorsEl.innerHTML = '';
        }
        
    } catch (error) {
        alert('Error: ' + error.message);
        document.getElementById('contactProgress').style.display = 'none';
    }
}

// ============ MESSAGE BLASTER FUNCTIONS ============

function showMessageBlaster() {
    document.getElementById('messageBlasterModal').style.display = 'flex';
    document.getElementById('messageProgress').style.display = 'none';
    document.getElementById('messageResults').style.display = 'none';
}

function closeMessageBlaster() {
    document.getElementById('messageBlasterModal').style.display = 'none';
    document.getElementById('messageUserIds').value = '';
    document.getElementById('messageText').value = '';
}

async function startSendMessages() {
    const userIdsText = document.getElementById('messageUserIds').value.trim();
    const message = document.getElementById('messageText').value.trim();
    const delay = parseInt(document.getElementById('messageDelay').value);
    
    if (!userIdsText) {
        alert('Please enter user IDs');
        return;
    }
    
    if (!message) {
        alert('Please enter a message');
        return;
    }
    
    // Parse user IDs
    let userIds = [];
    if (userIdsText.includes(',')) {
        userIds = userIdsText.split(',').map(id => id.trim()).filter(id => id);
    } else {
        userIds = userIdsText.split('\n').map(id => id.trim()).filter(id => id);
    }
    
    if (userIds.length === 0) {
        alert('No valid user IDs found');
        return;
    }
    
    const confirmMsg = `Send message to ${userIds.length} users?\n\nDelay: ${delay}s between messages\nTotal time: ~${Math.ceil(userIds.length * delay / 60)} minutes\n\n⚠️ WARNING: This could get you banned if detected as spam!`;
    
    if (!confirm(confirmMsg)) {
        return;
    }
    
    // Show progress card
    document.getElementById('messageProgress').style.display = 'block';
    document.getElementById('messageResults').style.display = 'none';
    
    // Start polling for queue updates
    startQueuePolling();
    
    try {
        // Start the blasting (non-blocking)
        fetch('/api/send-messages', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                user_ids: userIds,
                message: message,
                delay: delay
            })
        }).then(response => response.json())
          .then(data => {
              // Stop polling when complete
              stopQueuePolling();
              
              if (data.error) {
                  alert('Error: ' + data.error);
                  document.getElementById('messageProgress').style.display = 'none';
                  return;
              }
              
              // Show final results
              showFinalResults(data);
          })
          .catch(error => {
              stopQueuePolling();
              alert('Error: ' + error.message);
              document.getElementById('messageProgress').style.display = 'none';
          });
        
    } catch (error) {
        stopQueuePolling();
        alert('Error: ' + error.message);
        document.getElementById('messageProgress').style.display = 'none';
    }
}

// Start polling queue status
function startQueuePolling() {
    if (queuePollingInterval) {
        clearInterval(queuePollingInterval);
    }
    
    // Poll every second
    queuePollingInterval = setInterval(updateQueueStatus, 1000);
    
    // Initial update
    updateQueueStatus();
}

// Stop polling
function stopQueuePolling() {
    if (queuePollingInterval) {
        clearInterval(queuePollingInterval);
        queuePollingInterval = null;
    }
}

// Update queue status from API
async function updateQueueStatus() {
    try {
        const response = await fetch('/api/message-queue-status');
        const data = await response.json();
        
        if (data.success && data.status.is_running) {
            const status = data.status;
            
            // Update stats
            document.getElementById('queueTotal').textContent = status.total_contacts;
            document.getElementById('queueSent').textContent = status.sent;
            document.getElementById('queueFailed').textContent = status.failed;
            document.getElementById('queueQueued').textContent = status.queued;
            
            // Update counts in tabs
            document.getElementById('sentCount').textContent = status.sent;
            document.getElementById('failedCount').textContent = status.failed;
            
            // Update progress
            document.getElementById('progressPercent').textContent = status.progress_percentage + '%';
            document.getElementById('messageProgressBar').style.width = status.progress_percentage + '%';
            document.getElementById('progressText').textContent = `Processing ${status.sent + status.failed} of ${status.total_contacts}`;
            
            // Update current contact
            document.getElementById('currentContact').textContent = status.current_contact || 'Waiting...';
            
            // Update time remaining
            if (status.estimated_time_remaining > 0) {
                document.getElementById('timeRemaining').textContent = formatTime(status.estimated_time_remaining);
            } else {
                document.getElementById('timeRemaining').textContent = 'Calculating...';
            }
            
            // Update current delay
            document.getElementById('currentDelay').textContent = status.current_delay.toFixed(1) + 's';
            
            // Update safety badge
            const safetyBadge = document.getElementById('safetyBadge');
            safetyBadge.textContent = status.safety_status;
            safetyBadge.className = 'safety-badge ' + status.safety_status;
            
            // Update sent list
            updateFeedList('sent', status.sent_list);
            
            // Update failed list
            updateFeedList('failed', status.failed_list);
        }
    } catch (error) {
        console.error('Error updating queue status:', error);
    }
}

// Update feed list (sent or failed)
function updateFeedList(type, items) {
    const listId = type === 'sent' ? 'sentList' : 'failedList';
    const listEl = document.getElementById(listId);
    
    if (!items || items.length === 0) {
        listEl.innerHTML = `<p class="text-muted">No ${type} messages yet...</p>`;
        return;
    }
    
    // Show only last 10 items (most recent)
    const recentItems = items.slice(-10).reverse();
    
    listEl.innerHTML = recentItems.map(item => {
        const time = item.timestamp ? new Date(item.timestamp).toLocaleTimeString() : '';
        const cssClass = type === 'sent' ? 'success' : 'error';
        
        if (type === 'sent') {
            return `
                <div class="feed-item ${cssClass}">
                    <div class="feed-item-info">
                        <div class="feed-item-name">✅ ${item.name || 'User ' + item.id}</div>
                        <div class="feed-item-detail">${item.username ? '@' + item.username : 'ID: ' + item.id}</div>
                    </div>
                    <div class="feed-item-time">${time}</div>
                </div>
            `;
        } else {
            return `
                <div class="feed-item ${cssClass}">
                    <div class="feed-item-info">
                        <div class="feed-item-name">❌ User ${item.id}</div>
                        <div class="feed-item-detail">${item.reason || 'Unknown error'}</div>
                    </div>
                    <div class="feed-item-time">${time}</div>
                </div>
            `;
        }
    }).join('');
}

// Show final results
function showFinalResults(data) {
    document.getElementById('messageProgress').style.display = 'none';
    document.getElementById('messageResults').style.display = 'block';
    document.getElementById('messageSent').textContent = data.success;
    document.getElementById('messageFailed').textContent = data.failed;
}

// Format time in seconds to human readable
function formatTime(seconds) {
    if (seconds < 60) {
        return Math.round(seconds) + ' seconds';
    } else if (seconds < 3600) {
        const mins = Math.floor(seconds / 60);
        const secs = Math.round(seconds % 60);
        return `${mins}m ${secs}s`;
    } else {
        const hours = Math.floor(seconds / 3600);
        const mins = Math.floor((seconds % 3600) / 60);
        return `${hours}h ${mins}m`;
    }
}

// Close modal when clicking outside
window.onclick = function(event) {
    const contactModal = document.getElementById('contactManagerModal');
    const messageModal = document.getElementById('messageBlasterModal');
    
    if (event.target === contactModal) {
        closeContactManager();
    }
    if (event.target === messageModal) {
        closeMessageBlaster();
    }
}
