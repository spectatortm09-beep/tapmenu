export function formatPrice(value) {
  const num = Number(value) || 0;
  const formatted = Number.isInteger(num)
    ? num.toLocaleString('ru-RU')
    : num.toLocaleString('ru-RU', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  return `${formatted} ₽`;
}

export function getContrastText(hexColor) {
  if (!hexColor || !hexColor.startsWith('#') || hexColor.length !== 7) {
    return '#FFFFFF';
  }
  const r = parseInt(hexColor.slice(1, 3), 16);
  const g = parseInt(hexColor.slice(3, 5), 16);
  const b = parseInt(hexColor.slice(5, 7), 16);
  const luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255;
  return luminance > 0.6 ? '#141414' : '#FFFFFF';
}

export function sanitizeTableNumber(raw) {
  if (!raw) return '';
  const beforeJunk = String(raw).split(/[/?#\\]/)[0];
  return beforeJunk.replace(/[^0-9A-Za-zА-Яа-яЁё\- ]/g, '').trim().slice(0, 12);
}
