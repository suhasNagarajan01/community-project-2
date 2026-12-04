/**
 * Daily Wage Platform Mode Controller
 * Uses the single unified Emerald Green & Crisp White theme with Light/Dark mode
 */
(function () {
  const STORAGE_MODE_KEY = 'dailywage_mode_pref';

  function initTheme() {
    const html = document.documentElement;
    let mode = localStorage.getItem(STORAGE_MODE_KEY) || html.getAttribute('data-mode') || 'light';
    applyTheme('green', mode);
  }

  function applyTheme(theme, mode) {
    const html = document.documentElement;
    const metaColorScheme = document.querySelector('meta[name="color-scheme"]');

    html.setAttribute('data-theme', 'green');
    html.setAttribute('data-mode', mode);
    html.setAttribute('data-bs-theme', mode === 'dark' ? 'dark' : 'light');

    if (metaColorScheme) {
      metaColorScheme.setAttribute('content', mode === 'dark' ? 'dark' : 'light');
    }

    localStorage.setItem(STORAGE_MODE_KEY, mode);
  }

  // Expose global controller
  window.DailyWageTheme = {
    setTheme: function () {
      const mode = localStorage.getItem(STORAGE_MODE_KEY) || document.documentElement.getAttribute('data-mode') || 'light';
      applyTheme('green', mode);
    },

    toggleMode: function () {
      const currentMode = localStorage.getItem(STORAGE_MODE_KEY) || document.documentElement.getAttribute('data-mode') || 'light';
      const newMode = currentMode === 'dark' ? 'light' : 'dark';
      applyTheme('green', newMode);

      fetch('/accounts/toggle-theme/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded',
          'X-CSRFToken': getCsrfToken(),
        },
        body: `theme=green&mode=${encodeURIComponent(newMode)}`
      }).catch(err => console.debug('Theme sync:', err));
    }
  };

  function getCsrfToken() {
    const cookie = document.cookie.split('; ').find(row => row.startsWith('csrftoken='));
    return cookie ? cookie.split('=')[1] : '';
  }

  initTheme();
})();
