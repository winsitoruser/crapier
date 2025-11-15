/**
 * Contact Management JavaScript
 * Handles all contact-related functionality
 */

let allContacts = [];
let filteredContacts = [];
let selectedContacts = new Set();
let currentPage = 1;
const contactsPerPage = 20;

// Auto-load on page load
document.addEventListener('DOMContentLoaded', function() {
    loadContacts();
});

// ============ LOAD CONTACTS ============

async function loadContacts() {
    const loadingEl = document.getElementById('contactsLoading');
    const errorEl = document.getElementById('contactsError');
    const contentEl = document.getElementById('contactsContent');
    
    // Show loading
    loadingEl.style.display = 'flex';
    errorEl.style.display = 'none';
    contentEl.style.display = 'none';
    
    try {
        const response = await fetch('/api/contacts/list');
        const data = await response.json();
        
        if (data.success) {
            allContacts = data.contacts;
            filteredContacts = [...allContacts];
            
            // Update UI
            document.getElementById('totalContacts').textContent = allContacts.length;
            
            // Display contacts
            displayContacts();
            
            // Show content
            loadingEl.style.display = 'none';
            contentEl.style.display = 'block';
        } else {
            throw new Error(data.error || 'Failed to load contacts');
        }
    } catch (error) {
        console.error('Error loading contacts:', error);
        loadingEl.style.display = 'none';
        errorEl.style.display = 'flex';
        document.getElementById('contactsErrorText').textContent = error.message;
    }
}

// ============ DISPLAY CONTACTS ============

function displayContacts() {
    const tbody = document.getElementById('contactsTableBody');
    
    // Calculate pagination
    const startIndex = (currentPage - 1) * contactsPerPage;
    const endIndex = Math.min(startIndex + contactsPerPage, filteredContacts.length);
    const paginatedContacts = filteredContacts.slice(startIndex, endIndex);
    
    // Clear table
    tbody.innerHTML = '';
    
    if (paginatedContacts.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="6" style="text-align: center; padding: 40px;">
                    <i class="fas fa-inbox" style="font-size: 3rem; color: #dee2e6;"></i>
                    <p style="margin-top: 16px; color: #6c757d;">No contacts found</p>
                </td>
            </tr>
        `;
        return;
    }
    
    // Display contacts
    paginatedContacts.forEach(contact => {
        const row = createContactRow(contact);
        tbody.appendChild(row);
    });
    
    // Update pagination
    updatePagination();
    
    // Update selection count
    updateSelectionCount();
}

// Create contact row
function createContactRow(contact) {
    const tr = document.createElement('tr');
    
    // Get initials for avatar
    const initials = getInitials(contact.first_name, contact.last_name);
    
    // Check if selected
    const isSelected = selectedContacts.has(contact.id);
    
    // Build badges
    let badges = '';
    if (contact.is_verified) badges += '<span class="badge badge-verified"><i class="fas fa-check-circle"></i> Verified</span> ';
    if (contact.is_premium) badges += '<span class="badge badge-premium"><i class="fas fa-star"></i> Premium</span> ';
    if (contact.mutual_contact) badges += '<span class="badge badge-mutual"><i class="fas fa-handshake"></i> Mutual</span>';
    
    // Status
    const isOnline = contact.status && contact.status.includes('Online');
    
    tr.innerHTML = `
        <td>
            <input 
                type="checkbox" 
                class="contact-checkbox" 
                data-id="${contact.id}"
                ${isSelected ? 'checked' : ''}
                onchange="toggleContactSelection(${contact.id})"
            >
        </td>
        <td>
            <div class="contact-info">
                <div class="contact-avatar">${initials}</div>
                <div class="contact-details">
                    <div class="contact-name">
                        ${escapeHtml(contact.first_name)} ${escapeHtml(contact.last_name)}
                        ${contact.is_bot ? '<i class="fas fa-robot" title="Bot"></i>' : ''}
                    </div>
                    <div class="contact-badges">${badges}</div>
                </div>
            </div>
        </td>
        <td>
            ${contact.username ? 
                `<a href="https://t.me/${contact.username}" target="_blank">@${escapeHtml(contact.username)}</a>` : 
                '<span style="color: #6c757d;">—</span>'
            }
        </td>
        <td>${contact.phone || '<span style="color: #6c757d;">—</span>'}</td>
        <td>
            <div class="status-indicator">
                <span class="status-dot ${isOnline ? 'online' : 'offline'}"></span>
                ${isOnline ? 'Online' : 'Offline'}
            </div>
        </td>
        <td>
            <div class="action-buttons">
                <button class="btn btn-sm btn-primary btn-icon" onclick="sendMessageTo(${contact.id})" title="Send Message">
                    <i class="fas fa-paper-plane"></i>
                </button>
                <button class="btn btn-sm btn-danger btn-icon" onclick="deleteContact(${contact.id})" title="Delete Contact">
                    <i class="fas fa-trash"></i>
                </button>
            </div>
        </td>
    `;
    
    return tr;
}

// Get initials from name
function getInitials(firstName, lastName) {
    const first = firstName ? firstName.charAt(0).toUpperCase() : '';
    const last = lastName ? lastName.charAt(0).toUpperCase() : '';
    return first + last || '?';
}

// Escape HTML
function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ============ PAGINATION ============

function updatePagination() {
    const totalPages = Math.ceil(filteredContacts.length / contactsPerPage);
    const startIndex = (currentPage - 1) * contactsPerPage;
    const endIndex = Math.min(startIndex + contactsPerPage, filteredContacts.length);
    
    // Update info
    document.getElementById('showingStart').textContent = filteredContacts.length > 0 ? startIndex + 1 : 0;
    document.getElementById('showingEnd').textContent = endIndex;
    document.getElementById('showingTotal').textContent = filteredContacts.length;
    
    // Build pagination buttons
    const controls = document.getElementById('paginationControls');
    controls.innerHTML = '';
    
    if (totalPages <= 1) return;
    
    // Previous button
    const prevBtn = document.createElement('button');
    prevBtn.className = 'page-btn';
    prevBtn.innerHTML = '<i class="fas fa-chevron-left"></i>';
    prevBtn.disabled = currentPage === 1;
    prevBtn.onclick = () => goToPage(currentPage - 1);
    controls.appendChild(prevBtn);
    
    // Page numbers
    const maxButtons = 7;
    let startPage = Math.max(1, currentPage - Math.floor(maxButtons / 2));
    let endPage = Math.min(totalPages, startPage + maxButtons - 1);
    
    if (endPage - startPage < maxButtons - 1) {
        startPage = Math.max(1, endPage - maxButtons + 1);
    }
    
    for (let i = startPage; i <= endPage; i++) {
        const pageBtn = document.createElement('button');
        pageBtn.className = 'page-btn' + (i === currentPage ? ' active' : '');
        pageBtn.textContent = i;
        pageBtn.onclick = () => goToPage(i);
        controls.appendChild(pageBtn);
    }
    
    // Next button
    const nextBtn = document.createElement('button');
    nextBtn.className = 'page-btn';
    nextBtn.innerHTML = '<i class="fas fa-chevron-right"></i>';
    nextBtn.disabled = currentPage === totalPages;
    nextBtn.onclick = () => goToPage(currentPage + 1);
    controls.appendChild(nextBtn);
}

function goToPage(page) {
    currentPage = page;
    displayContacts();
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

// ============ SEARCH & FILTER ============

function filterContacts() {
    const searchTerm = document.getElementById('contactSearch').value.toLowerCase();
    const filterType = document.getElementById('filterType').value;
    
    filteredContacts = allContacts.filter(contact => {
        // Search filter
        const searchMatch = 
            contact.first_name.toLowerCase().includes(searchTerm) ||
            contact.last_name.toLowerCase().includes(searchTerm) ||
            (contact.username && contact.username.toLowerCase().includes(searchTerm)) ||
            (contact.phone && contact.phone.includes(searchTerm));
        
        if (!searchMatch) return false;
        
        // Type filter
        switch (filterType) {
            case 'verified':
                return contact.is_verified;
            case 'premium':
                return contact.is_premium;
            case 'mutual':
                return contact.mutual_contact;
            case 'has_username':
                return contact.username && contact.username.length > 0;
            default:
                return true;
        }
    });
    
    currentPage = 1;
    displayContacts();
}

function sortContacts() {
    const sortBy = document.getElementById('sortBy').value;
    
    switch (sortBy) {
        case 'name':
            filteredContacts.sort((a, b) => {
                const nameA = (a.first_name + ' ' + a.last_name).toLowerCase();
                const nameB = (b.first_name + ' ' + b.last_name).toLowerCase();
                return nameA.localeCompare(nameB);
            });
            break;
        case 'username':
            filteredContacts.sort((a, b) => {
                const usernameA = a.username || '';
                const usernameB = b.username || '';
                return usernameA.localeCompare(usernameB);
            });
            break;
        case 'recent':
            // Reverse order (assuming most recent are last)
            filteredContacts.reverse();
            break;
    }
    
    displayContacts();
}

// ============ SELECTION ============

function toggleSelectAll() {
    const checked = document.getElementById('selectAll').checked;
    
    if (checked) {
        // Select all filtered contacts
        filteredContacts.forEach(contact => selectedContacts.add(contact.id));
    } else {
        // Deselect all
        selectedContacts.clear();
    }
    
    displayContacts();
}

function toggleContactSelection(contactId) {
    if (selectedContacts.has(contactId)) {
        selectedContacts.delete(contactId);
    } else {
        selectedContacts.add(contactId);
    }
    
    updateSelectionCount();
    
    // Update select all checkbox
    const allSelected = filteredContacts.every(c => selectedContacts.has(c.id));
    document.getElementById('selectAll').checked = allSelected;
}

function updateSelectionCount() {
    const count = selectedContacts.size;
    document.getElementById('selectedCount').textContent = `(${count} selected)`;
    
    // Show/hide bulk actions
    const bulkActions = document.getElementById('bulkActions');
    bulkActions.style.display = count > 0 ? 'flex' : 'none';
}

// ============ BULK ACTIONS ============

async function bulkDelete() {
    if (selectedContacts.size === 0) {
        alert('No contacts selected');
        return;
    }
    
    if (!confirm(`Delete ${selectedContacts.size} contacts? This cannot be undone!`)) {
        return;
    }
    
    try {
        const userIds = Array.from(selectedContacts);
        
        const response = await fetch('/api/contacts/delete', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ user_ids: userIds })
        });
        
        const data = await response.json();
        
        if (data.error) {
            throw new Error(data.error);
        }
        
        alert(`Deleted ${data.success} contacts successfully!`);
        
        // Clear selection and reload
        selectedContacts.clear();
        loadContacts();
        
    } catch (error) {
        alert('Error: ' + error.message);
    }
}

function bulkExport() {
    if (selectedContacts.size === 0) {
        alert('No contacts selected');
        return;
    }
    
    const selectedContactsData = allContacts.filter(c => selectedContacts.has(c.id));
    exportContactsData(selectedContactsData, 'selected_contacts');
}

async function bulkMessage() {
    if (selectedContacts.size === 0) {
        alert('No contacts selected');
        return;
    }
    
    const userIds = Array.from(selectedContacts);
    
    // Store in sessionStorage and redirect
    sessionStorage.setItem('messageTargets', JSON.stringify(userIds));
    window.location.href = '/messages';
}

// ============ INDIVIDUAL ACTIONS ============

async function deleteContact(contactId) {
    if (!confirm('Delete this contact? This cannot be undone!')) {
        return;
    }
    
    try {
        const response = await fetch('/api/contacts/delete', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ user_ids: [contactId] })
        });
        
        const data = await response.json();
        
        if (data.error) {
            throw new Error(data.error);
        }
        
        alert('Contact deleted successfully!');
        loadContacts();
        
    } catch (error) {
        alert('Error: ' + error.message);
    }
}

function sendMessageTo(contactId) {
    sessionStorage.setItem('messageTargets', JSON.stringify([contactId]));
    window.location.href = '/messages';
}

// ============ ADD CONTACT ============

async function addSingleContact(event) {
    event.preventDefault();
    
    const firstName = document.getElementById('contactFirstName').value.trim();
    const lastName = document.getElementById('contactLastName').value.trim();
    const phone = document.getElementById('contactPhone').value.trim();
    
    if (!firstName || !phone) {
        alert('First name and phone are required');
        return;
    }
    
    try {
        const response = await fetch('/api/contacts/import', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                contacts: [{
                    first_name: firstName,
                    last_name: lastName,
                    phone: phone
                }]
            })
        });
        
        const data = await response.json();
        
        if (data.error) {
            throw new Error(data.error);
        }
        
        alert('Contact added successfully!');
        
        // Clear form
        document.getElementById('addContactForm').reset();
        
        // Reload contacts
        loadContacts();
        
    } catch (error) {
        alert('Error: ' + error.message);
    }
}

// ============ IMPORT/EXPORT ============

function showImportModal() {
    document.getElementById('importModal').style.display = 'flex';
}

function closeImportModal() {
    document.getElementById('importModal').style.display = 'none';
    document.getElementById('importFileSection').style.display = 'none';
    document.getElementById('importScrapedSection').style.display = 'none';
}

function selectImportType(type) {
    document.getElementById('importFileSection').style.display = type !== 'scraped' ? 'block' : 'none';
    document.getElementById('importScrapedSection').style.display = type === 'scraped' ? 'block' : 'none';
    
    if (type !== 'scraped') {
        const fileInput = document.getElementById('importFile');
        fileInput.accept = type === 'csv' ? '.csv' : '.json';
    }
}

async function processImport() {
    const fileInput = document.getElementById('importFile');
    const file = fileInput.files[0];
    
    if (!file) {
        alert('Please select a file');
        return;
    }
    
    try {
        const text = await file.text();
        let contacts = [];
        
        if (file.name.endsWith('.csv')) {
            contacts = parseCSV(text);
        } else if (file.name.endsWith('.json')) {
            contacts = JSON.parse(text);
        } else {
            throw new Error('Unsupported file format');
        }
        
        if (!Array.isArray(contacts) || contacts.length === 0) {
            throw new Error('No valid contacts found in file');
        }
        
        const response = await fetch('/api/contacts/import', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ contacts })
        });
        
        const data = await response.json();
        
        if (data.error) {
            throw new Error(data.error);
        }
        
        alert(`Imported ${data.success} contacts successfully!`);
        closeImportModal();
        loadContacts();
        
    } catch (error) {
        alert('Error: ' + error.message);
    }
}

function parseCSV(text) {
    const lines = text.split('\n').filter(line => line.trim());
    const contacts = [];
    
    // Skip header if present
    const startIndex = lines[0].toLowerCase().includes('first_name') ? 1 : 0;
    
    for (let i = startIndex; i < lines.length; i++) {
        const parts = lines[i].split(',').map(p => p.trim());
        if (parts.length >= 3) {
            contacts.push({
                first_name: parts[0],
                last_name: parts[1],
                phone: parts[2]
            });
        }
    }
    
    return contacts;
}

function exportContacts() {
    exportContactsData(allContacts, 'all_contacts');
}

function exportContactsData(contacts, filename) {
    // Create JSON
    const json = JSON.stringify(contacts, null, 2);
    const blob = new Blob([json], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    
    // Download
    const a = document.createElement('a');
    a.href = url;
    a.download = `${filename}_${new Date().toISOString().split('T')[0]}.json`;
    a.click();
    
    URL.revokeObjectURL(url);
}

// Close modal on outside click
window.onclick = function(event) {
    const modal = document.getElementById('importModal');
    if (event.target === modal) {
        closeImportModal();
    }
}
