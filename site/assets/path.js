// The boxes that a reader ticks, kept in this browser and nowhere else.
const KEY = 'ozarland:path';
const read = () => { try { return JSON.parse(localStorage.getItem(KEY)) ?? []; } catch { return []; } };
const boxes = document.querySelectorAll('.step input');
for (const box of boxes) box.checked = read().includes(box.value);
document.addEventListener('change', ({ target }) => {
  if (!target.matches('.step input')) return;
  const rest = read().filter((url) => url !== target.value);
  try { localStorage.setItem(KEY, JSON.stringify(target.checked ? [...rest, target.value] : rest)); } catch { /* the box still shows its state */ }
});
