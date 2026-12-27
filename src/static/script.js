// Progressive enhancement only: every page reads without this file.
document.documentElement.classList.add('js');

const menuButton = document.querySelector('.menu-button');
const menu = document.getElementById('menu');
const toggleMenu = (open) => {
  menu.classList.toggle('open', open);
  menuButton.setAttribute('aria-expanded', String(open));
};
menuButton.addEventListener('click', () => toggleMenu(!menu.classList.contains('open')));
menu.addEventListener('click', (event) => event.target.closest('a') && toggleMenu(false));
document.addEventListener('keydown', (event) => {
  if (event.key === 'Escape' && menu.classList.contains('open')) {
    toggleMenu(false);
    menuButton.focus();
  }
});

// Home page: the three steps of the example review
const demo = document.getElementById('demo');
demo?.addEventListener('click', (event) => {
  const step = event.target.closest('[data-go]')?.dataset.go;
  if (!step) return;
  demo.dataset.step = step;
  demo.querySelector(`button.s${step}`).focus();
});

// Get started: copy buttons
for (const pre of document.querySelectorAll('pre[data-copy]')) {
  const box = document.createElement('div');
  box.className = 'code';
  const button = document.createElement('button');
  button.type = 'button';
  button.textContent = pre.dataset.copy;
  button.addEventListener('click', async () => {
    await navigator.clipboard.writeText(pre.textContent);
    button.textContent = pre.dataset.copied;
    setTimeout(() => (button.textContent = pre.dataset.copy), 2000);
  });
  pre.replaceWith(box);
  box.append(pre, button);
}

// Integrations: search and category filter
const search = document.getElementById('search');
if (search) {
  const cards = [...document.querySelectorAll('#cards > li')];
  const filters = [...document.querySelectorAll('[data-filter]')];
  const plain = (text) => text.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
  const apply = () => {
    const category = filters.find((button) => button.ariaPressed === 'true').dataset.filter;
    const words = plain(search.value).split(/\s+/).filter(Boolean);
    let shown = 0;
    for (const card of cards) {
      const text = plain(card.textContent);
      card.hidden = !((!category || card.dataset.category === category) && words.every((word) => text.includes(word)));
      shown += !card.hidden;
    }
    document.getElementById('count').textContent = shown;
    document.getElementById('empty').hidden = shown > 0;
  };
  search.addEventListener('input', apply);
  for (const button of filters) {
    button.addEventListener('click', () => {
      for (const other of filters) other.setAttribute('aria-pressed', String(other === button));
      apply();
    });
  }
}

// Contact: the address is only decoded on a click, and appears in no page nor file in clear
const mail = document.getElementById('mail');
document.getElementById('mail-show')?.addEventListener('click', () => {
  const code = [70, 73, 73, 92, 72, 73, 95, 108, 94, 75, 76, 69, 67, 91, 71, 77, 24, 68, 82, 78, 80, 95, 76, 18, 83, 91, 75];
  const address = String.fromCharCode(...code.map((value, index) => value ^ (index + 37)));
  const write = document.getElementById('mail-write');
  document.getElementById('mail-address').textContent = address;
  write.href = `mailto:${address}`;
  mail.querySelector('.mail-ask').hidden = true;
  mail.querySelector('.mail-shown').hidden = false;
  write.focus();
  const copy = document.getElementById('mail-copy');
  copy.addEventListener('click', async () => {
    await navigator.clipboard.writeText(address);
    copy.textContent = copy.dataset.copied;
  });
});
