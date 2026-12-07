/**
 * Homelab Portal - API Client
 * Modern fetch wrapper with error handling, auth, and TypeScript-like JSDoc
 */

class ApiError extends Error {
  constructor(message, status, data = null) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.data = data;
  }
}

/**
 * @typedef {Object} RequestOptions
 * @property {string} [method='GET']
 * @property {Object} [headers]
 * @property {Object|FormData} [body]
 * @property {boolean} [json=true]
 */

/**
 * @param {string} url
 * @param {RequestOptions} [options]
 * @returns {Promise<any>}
 */
async function apiRequest(url, options = {}) {
  const {
    method = 'GET',
    headers = {},
    body,
    json = true,
  } = options;

  const config = {
    method,
    headers: {
      ...(json && body && !(body instanceof FormData) ? { 'Content-Type': 'application/json' } : {}),
      ...headers,
    },
    credentials: 'same-origin',
  };

  if (body) {
    config.body = json && !(body instanceof FormData) ? JSON.stringify(body) : body;
  }

  try {
    const response = await fetch(url, config);

    // Handle auth redirects
    if (response.status === 401) {
      window.location.href = '/login';
      throw new ApiError('Unauthorized', 401);
    }

    const contentType = response.headers.get('content-type');
    const isJson = contentType && contentType.includes('application/json');
    const data = isJson ? await response.json() : await response.text();

    if (!response.ok) {
      const message = isJson && data?.error ? data.error : `Request failed with status ${response.status}`;
      throw new ApiError(message, response.status, data);
    }

    return data;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    // Network or parsing error
    throw new ApiError(error.message || 'Network error', 0);
  }
}

/**
 * GET request
 * @param {string} url
 * @returns {Promise<any>}
 */
function get(url) {
  return apiRequest(url, { method: 'GET' });
}

/**
 * POST request
 * @param {string} url
 * @param {Object|FormData} body
 * @returns {Promise<any>}
 */
function post(url, body) {
  return apiRequest(url, { method: 'POST', body });
}

/**
 * PUT request
 * @param {string} url
 * @param {Object} body
 * @returns {Promise<any>}
 */
function put(url, body) {
  return apiRequest(url, { method: 'PUT', body });
}

/**
 * DELETE request
 * @param {string} url
 * @returns {Promise<any>}
 */
function del(url) {
  return apiRequest(url, { method: 'DELETE' });
}

/**
 * Upload file
 * @param {string} url
 * @param {FormData} formData
 * @returns {Promise<any>}
 */
function upload(url, formData) {
  return apiRequest(url, { method: 'POST', body: formData, json: false });
}

// Export as ES module and global
const Api = { get, post, put, delete: del, upload, ApiError };

// Make available globally for non-module scripts
if (typeof window !== 'undefined') {
  window.Api = Api;
}

// Also support module imports
if (typeof module !== 'undefined' && module.exports) {
  module.exports = Api;
}

export default Api;
export { get, post, put, del as delete, upload, ApiError };