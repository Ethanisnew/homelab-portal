/**
 * Homelab Portal - Login Page JavaScript
 * Handles authentication form submission
 */

import { post } from './api.js';

document.addEventListener('DOMContentLoaded', () => {
  const form = document.getElementById('login-form');
  const usernameInput = document.getElementById('username');
  const passwordInput = document.getElementById('password');
  const errorEl = document.getElementById('error-msg');
  const submitBtn = form.querySelector('button[type="submit"]');

  if (!form) return;

  // Focus username on load
  usernameInput?.focus();

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const username = usernameInput.value.trim();
    const password = passwordInput.value;

    if (!username || !password) {
      showError('Please enter both username and password');
      return;
    }

    // Disable form during submit
    setFormLoading(true);
    hideError();

    try {
      const response = await post('/api/login', { username, password });
      
      // Success - redirect to dashboard
      window.location.href = '/';
    } catch (error) {
      showError(error.message || 'Invalid username or password');
      passwordInput.value = '';
      passwordInput.focus();
    } finally {
      setFormLoading(false);
    }
  });

  function setFormLoading(loading) {
    submitBtn.disabled = loading;
    submitBtn.textContent = loading ? 'Signing in…' : 'Sign in';
    usernameInput.disabled = loading;
    passwordInput.disabled = loading;
  }

  function showError(message) {
    errorEl.textContent = message;
    errorEl.style.display = 'block';
    errorEl.setAttribute('role', 'alert');
  }

  function hideError() {
    errorEl.style.display = 'none';
  }

  // Clear error on input
  [usernameInput, passwordInput].forEach(input => {
    input.addEventListener('input', hideError);
  });

  // Handle Enter key in password field
  passwordInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') {
      form.dispatchEvent(new Event('submit'));
    }
  });
});