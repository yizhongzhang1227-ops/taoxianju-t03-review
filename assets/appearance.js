/* A native select keeps keyboard, screen reader and mobile picker behavior. */
;(() => {
  const root = document.documentElement;
  const key = 'saig.taoxianju.appearance.v1.' + (location.pathname.startsWith('/owner') ? 'owner' : 'guest');
  const scheme = matchMedia('(prefers-color-scheme: dark)');
  const modes = ['system', 'light', 'dark', 'native'];
  const meta = document.querySelector('meta[name="theme-color"]');
  const initial = meta?.content;
  let choice = 'native';
  function read() {
    try { return localStorage.getItem(key); } catch { return choice; }
  }
  function apply(value) {
    choice = modes.includes(value) ? value : 'native';
    const effective = choice === 'system' ? (scheme.matches ? 'dark' : 'light') : choice;
    if (effective === 'native') root.removeAttribute('data-ui');
    else root.dataset.ui = effective;
    if (meta) meta.content = effective === 'native' ? initial : effective === 'dark' ? '#121416' : '#ffffff';
    document.querySelectorAll('ui-appearance select').forEach(el => {
      el.value = choice;
      el.title = el.getAttribute('aria-label') + ' · ' + el.selectedOptions[0].text;
    });
  }
  function populate(host) {
    const en = root.lang.startsWith('en');
    const label = en ? 'Appearance' : '外观';
    const titles = en ? ['System', 'Light', 'Dark', 'Original'] :
      ['跟随系统', '浅色（白）', '深色（黑）', '原生风格'];
    const select = document.createElement('select');
    select.setAttribute('aria-label', label);
    modes.forEach((value, i) => select.add(new Option(titles[i], value)));
    select.value = choice;
    select.title = label + ' · ' + select.selectedOptions[0].text;
    select.addEventListener('change', () => {
      apply(select.value);
      try { localStorage.setItem(key, choice); } catch { /* tab-only */ }
    });
    host.replaceChildren(en ? 'Theme' : label, select);
  }
  apply(read());
  customElements.define('ui-appearance', class extends HTMLElement {
    connectedCallback() { populate(this); }
  });
  new MutationObserver(() => document.querySelectorAll('ui-appearance').forEach(populate))
    .observe(root, {attributes: true, attributeFilter: ['lang']});
  const sync = () => { if (choice === 'system') apply(choice); };
  if (scheme.addEventListener) scheme.addEventListener('change', sync);
  else scheme.addListener(sync);
  addEventListener('storage', e => { if (e.key === key || e.key === null) apply(read()); });
  addEventListener('pageshow', e => { if (e.persisted) apply(read()); });
})();
