const STORAGE_PREFIX = 'tapmenu_cart_';

export function loadCart(slug) {
  if (!slug) return [];
  try {
    const raw = window.localStorage.getItem(`${STORAGE_PREFIX}${slug}`);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

export function saveCart(slug, items) {
  if (!slug) return;
  try {
    window.localStorage.setItem(`${STORAGE_PREFIX}${slug}`, JSON.stringify(items));
  } catch {
    // Игнорируем переполнение или запрет localStorage
  }
}
