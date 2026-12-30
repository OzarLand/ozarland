// The filter of the lists, the entry named in the address, and the form that opens GitHub with the text in place.
// Nothing typed here is sent before GitHub opens.
const group = document.querySelector('.show');
if (group) {
  group.hidden = false;
  group.addEventListener('click', ({ target }) => {
    const button = target.closest('button');
    if (!button) return;
    for (const other of group.children) other.setAttribute('aria-pressed', String(other === button));
    for (const talk of document.querySelectorAll('.talk')) talk.hidden = !['all', talk.dataset.state].includes(button.dataset.show);
  });
}

const reveal = () => {
  const talk = document.getElementById(location.hash.slice(1));
  if (!talk?.matches('.talk')) return;
  talk.querySelector('details').open = true;
  talk.scrollIntoView();
};
addEventListener('hashchange', reveal);
reveal();

// GitHub refuses an address that is too long.
const LONGEST = 7000;
for (const form of document.querySelectorAll('[data-ask]')) {
  form.addEventListener('submit', (event) => {
    const url = `${form.action}?${new URLSearchParams(new FormData(form))}`;
    const told = form.querySelector('.told');
    told.hidden = url.length <= LONGEST;
    if (told.hidden) return;
    event.preventDefault();
    told.textContent = 'This text is too long to travel to GitHub. Shorten it here, then add the rest on GitHub.';
  });
}
