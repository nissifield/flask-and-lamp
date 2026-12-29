// Runs before the first paint. Only an explicit choice writes a colour name.
(() => {
  'use strict';
  const key = 'flask-and-lamp.theme.v1';
  const themes = ['olive', 'white', 'dark'];
  const root = document.documentElement;
  let picker;

  function apply(value) {
    root.dataset.lampTheme = themes.includes(value) ? value : 'olive';
    if (picker) picker.value = root.dataset.lampTheme;
  }

  function restore() {
    try {
      apply(localStorage.getItem(key));
    } catch {
      // Private sessions and offline WebViews may have no persistent storage.
      apply(root.dataset.lampTheme);
    }
  }

  restore();
  window.addEventListener('storage', event => {
    if (event.key === key || event.key === null) restore();
  });
  window.addEventListener('pageshow', event => {
    if (event.persisted) restore();
  });
  document.addEventListener('DOMContentLoaded', () => {
    const header = document.querySelector('body > header');
    if (!header) return;
    const label = document.createElement('label');
    label.className = 'lamp-theme';
    label.textContent = 'Theme';
    picker = document.createElement('select');
    for (const value of themes) {
      picker.add(new Option(value[0].toUpperCase() + value.slice(1), value));
    }
    picker.value = root.dataset.lampTheme;
    picker.addEventListener('change', () => {
      apply(picker.value);
      try {
        localStorage.setItem(key, root.dataset.lampTheme);
      } catch {
        // The selection still applies to the current page.
      }
    });
    label.append(picker);
    header.append(label);
  });
})();
