/**
 * Homelab Portal - Main Entry Point
 * Imports and initializes all modules
 */

// Import styles
import '../css/style.css';

// Import modules
import './api.js';
import './app.js';
import './login.js';

// Initialize any global polyfills or setup
console.log('Homelab Portal - Client bundle loaded');

// Service Worker registration for offline support (optional)
if ('serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/sw.js').catch(() => {
      // SW registration failed - not critical
    });
  });
}