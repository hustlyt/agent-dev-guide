(() => {
  const storageKey = 'agent-course-theme';
  const root = document.documentElement;
  let theme = 'auto';

  function applyTheme(value) {
    theme = value === 'light' || value === 'dark' ? value : 'auto';
    if (theme === 'auto') {
      root.removeAttribute('data-theme');
    } else {
      root.dataset.theme = theme;
    }
  }

  try {
    applyTheme(localStorage.getItem(storageKey));
  } catch {
    // Storage may be blocked. The page still follows the system theme.
  }

  document.addEventListener('DOMContentLoaded', () => {
    const select = document.getElementById('theme');
    select.value = theme;
    select.closest('label').hidden = false;
    select.addEventListener('change', () => {
      applyTheme(select.value);
      try {
        localStorage.setItem(storageKey, theme);
      } catch {
        // The selection still applies to the current page.
      }
    });
  });
})();
