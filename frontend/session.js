/**
 * session.js — Nexus App Session Management
 * Stores JWT token and user info in cookies so session
 * persists across pages and browser restarts.
 *
 * Usage (include in every page):
 *   <script src="/static/session.js"></script>
 */

const Session = (() => {

  // ── Cookie helpers ──────────────────────────────────────────

  /** Set a cookie with an expiry (days). SameSite=Strict for security. */
  function setCookie(name, value, days = 1) {
    const expires = new Date(Date.now() + days * 864e5).toUTCString();
    document.cookie = `${name}=${encodeURIComponent(value)}; expires=${expires}; path=/; SameSite=Strict`;
  }

  /** Get a cookie value by name, or null if missing. */
  function getCookie(name) {
    const match = document.cookie
      .split('; ')
      .find(row => row.startsWith(name + '='));
    return match ? decodeURIComponent(match.split('=')[1]) : null;
  }

  /** Delete a cookie by name. */
  function deleteCookie(name) {
    document.cookie = `${name}=; expires=Thu, 01 Jan 1970 00:00:00 UTC; path=/; SameSite=Strict`;
  }

  // ── Public API ──────────────────────────────────────────────

  /** Save session after login. Expires in 1 day (matches JWT TTL). */
  function save(token, user) {
    setCookie('nexus_token', token, 1);
    setCookie('nexus_user',  JSON.stringify(user), 1);
  }

  /** Get the JWT token string, or null. */
  function getToken() {
    return getCookie('nexus_token');
  }

  /** Get the user object, or null. */
  function getUser() {
    const raw = getCookie('nexus_user');
    if (!raw) return null;
    try { return JSON.parse(raw); } catch { return null; }
  }

  /** Update stored user info (e.g. after profile edit). */
  function updateUser(user) {
    setCookie('nexus_user', JSON.stringify(user), 1);
  }

  /** Clear all session cookies (logout). */
  function clear() {
    deleteCookie('nexus_token');
    deleteCookie('nexus_user');
  }

  /** Clear cookies and go to a URL (used by Back buttons). */
  function clearAndGo(url) {
    deleteCookie('nexus_token');
    deleteCookie('nexus_user');
    window.location.href = url;
  }

  /** Returns Authorization header object ready for fetch(). */
  function authHeaders() {
    return {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${getToken()}`
    };
  }

  /**
   * Guard a page. Call at the top of every protected page.
   * @param {'user'|'admin'|'any'} role  — required role
   * @param {string} redirectTo          — where to send on failure
   */
  function guard(role, redirectTo) {
    const token = getToken();
    const user  = getUser();
    if (!token || !user) {
      window.location.href = redirectTo;
      return null;
    }
    if (role === 'admin' && user.role !== 'admin') {
      window.location.href = redirectTo;
      return null;
    }
    if (role === 'user' && user.role === 'admin') {
      // Admin trying to access user dashboard → send to admin dashboard
      window.location.href = '/app/admin_dashboard.html';
      return null;
    }
    return user;
  }

  return { save, getToken, getUser, updateUser, clear, clearAndGo, authHeaders, guard };
})();
