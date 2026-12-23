// Frontend application script
console.log('GK CRM Frontend loaded');

// API base URL - will be overridden by environment in production
const API_BASE = '/api';

// Check API health
async function checkApiHealth() {
    try {
        const response = await fetch(`${API_BASE}/health`);
        const data = await response.json();
        console.log('API Status:', data);
    } catch (error) {
        console.error('API not reachable', error);
    }
}

// Initialize on load
document.addEventListener('DOMContentLoaded', checkApiHealth);