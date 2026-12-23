const API_BASE = '/api';

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
  });

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const msg = data.detail || 'Произошла ошибка при обращении к серверу.';
    throw new Error(msg);
  }
  return data;
}

export const api = {
  getVenues: () => request('/venues/'),
  getVenueMenu: (slug) => request(`/venues/${encodeURIComponent(slug)}/menu/`),
  createOrder: (slug, payload) =>
    request(`/venues/${encodeURIComponent(slug)}/orders/`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  callWaiter: (slug, table) =>
    request(`/venues/${encodeURIComponent(slug)}/waiter/`, {
      method: 'POST',
      body: JSON.stringify({ table }),
    }),
};
