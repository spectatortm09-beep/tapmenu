import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import { ChevronLeft, QrCode, Search, UtensilsCrossed, X } from 'lucide-react';
import { api } from '../api';
import CartBar from '../components/CartBar';
import CheckoutSheet from '../components/CheckoutSheet';
import ItemSheet from '../components/ItemSheet';
import MenuItemCard from '../components/MenuItemCard';
import ModeToggle from '../components/ModeToggle';
import ServiceFooter from '../components/ServiceFooter';
import Toast from '../components/Toast';
import { loadCart, saveCart } from '../utils/cartStorage';
import { getContrastText, sanitizeTableNumber } from '../utils/format';

export default function VenueMenuPage() {
  const { slug } = useParams();
  const [searchParams] = useSearchParams();
  const tableFromUrl = sanitizeTableNumber(searchParams.get('table'));

  const [venue, setVenue] = useState(null);
  const [categories, setCategories] = useState([]);
  const [tags, setTags] = useState([]);
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [mode, setMode] = useState('dine_in');
  const [activeCategoryId, setActiveCategoryId] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [activeTagIds, setActiveTagIds] = useState([]);

  const [cart, setCart] = useState(() => loadCart(slug));
  const [sheetItem, setSheetItem] = useState(null);
  const [checkoutOpen, setCheckoutOpen] = useState(false);
  const [toastMsg, setToastMsg] = useState('');

  const showToast = useCallback((msg) => {
    setToastMsg(msg);
    setTimeout(() => {
      setToastMsg((curr) => (curr === msg ? '' : curr));
    }, 2800);
  }, []);

  useEffect(() => {
    setCart(loadCart(slug));
  }, [slug]);

  useEffect(() => {
    saveCart(slug, cart);
  }, [slug, cart]);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError('');

    api
      .getVenueMenu(slug)
      .then((data) => {
        if (cancelled) return;
        setVenue(data.venue);
        setCategories(data.categories || []);
        setTags(data.tags || []);
        setItems(data.items || []);
        setActiveCategoryId(null);
        setActiveTagIds([]);
        document.title = `${data.venue.name} — Меню`;
      })
      .catch((err) => {
        if (!cancelled) setError(err.message || 'Заведение не найдено');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [slug]);

  useEffect(() => {
    const root = document.documentElement;
    if (!venue) return;

    root.setAttribute('data-theme', venue.theme || 'craft');
    if (venue.accent_color) {
      root.style.setProperty('--accent', venue.accent_color);
      root.style.setProperty('--accent-fg', getContrastText(venue.accent_color));
    } else {
      root.style.removeProperty('--accent');
      root.style.removeProperty('--accent-fg');
    }

    return () => {
      root.setAttribute('data-theme', 'craft');
      root.style.removeProperty('--accent');
      root.style.removeProperty('--accent-fg');
    };
  }, [venue]);

  const filteredItems = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return items.filter((item) => {
      if (activeCategoryId !== null && item.category_id !== activeCategoryId) {
        return false;
      }
      if (q) {
        const haystack = `${item.name} ${item.description || ''}`.toLowerCase();
        if (!haystack.includes(q)) return false;
      }
      for (const tagId of activeTagIds) {
        if (!item.tags || !item.tags.some((t) => t.id === tagId)) return false;
      }
      return true;
    });
  }, [items, activeCategoryId, searchQuery, activeTagIds]);

  const groupedSections = useMemo(() => {
    if (activeCategoryId !== null) {
      const cat = categories.find((c) => c.id === activeCategoryId);
      return cat ? [{ category: cat, items: filteredItems }] : [];
    }
    return categories
      .map((cat) => ({
        category: cat,
        items: filteredItems.filter((item) => item.category_id === cat.id),
      }))
      .filter((sec) => sec.items.length > 0);
  }, [categories, filteredItems, activeCategoryId]);

  const toggleTag = (tagId) => {
    setActiveTagIds((prev) =>
      prev.includes(tagId) ? prev.filter((id) => id !== tagId) : [...prev, tagId]
    );
  };

  const makeSimpleKey = (itemId) => `${itemId}__simple`;

  const getSimpleQuantity = (itemId) => {
    const key = makeSimpleKey(itemId);
    const found = cart.find((c) => c.key === key);
    return found ? found.quantity : 0;
  };

  const handleQuickAdd = (item) => {
    const key = makeSimpleKey(item.id);
    setCart((prev) => {
      const existing = prev.find((c) => c.key === key);
      if (existing) {
        return prev.map((c) => (c.key === key ? { ...c, quantity: c.quantity + 1 } : c));
      }
      return [
        ...prev,
        {
          key,
          itemId: item.id,
          name: item.name,
          size: null,
          addons: [],
          comment: '',
          unitPrice: Number(item.price) || 0,
          quantity: 1,
        },
      ];
    });
  };

  const handleQuickDecrease = (item) => {
    const key = makeSimpleKey(item.id);
    setCart((prev) =>
      prev
        .map((c) => (c.key === key ? { ...c, quantity: c.quantity - 1 } : c))
        .filter((c) => c.quantity > 0)
    );
  };

  const handleAddFromSheet = ({ item, size, addons, quantity, comment, unitPrice }) => {
    const addonIdsKey = addons
      .map((a) => a.id)
      .sort((a, b) => a - b)
      .join(',');
    const isSimple = !size && addons.length === 0 && !comment;
    const key = isSimple
      ? makeSimpleKey(item.id)
      : `${item.id}__${size?.id || '0'}__${addonIdsKey}__${comment}`;

    setCart((prev) => {
      const existing = prev.find((c) => c.key === key);
      if (existing) {
        return prev.map((c) =>
          c.key === key ? { ...c, quantity: c.quantity + quantity } : c
        );
      }
      return [
        ...prev,
        {
          key,
          itemId: item.id,
          name: item.name,
          size: size ? { id: size.id, label: size.label } : null,
          addons: addons.map((a) => ({ id: a.id, label: a.label })),
          comment,
          unitPrice,
          quantity,
        },
      ];
    });
    showToast(`Добавлено: ${item.name}`);
  };

  const handleUpdateCartQty = (key, nextQty) => {
    setCart((prev) =>
      prev
        .map((c) => (c.key === key ? { ...c, quantity: nextQty } : c))
        .filter((c) => c.quantity > 0)
    );
  };

  const totalCount = cart.reduce((sum, c) => sum + c.quantity, 0);
  const totalPrice = cart.reduce((sum, c) => sum + c.unitPrice * c.quantity, 0);

  if (loading) {
    return (
      <div className="min-h-screen w-full max-w-[480px] mx-auto px-4 py-6 space-y-4">
        <div className="h-16 rounded-2xl animate-pulse" style={{ backgroundColor: 'var(--surface-muted)' }} />
        <div className="h-11 rounded-xl animate-pulse" style={{ backgroundColor: 'var(--surface-muted)' }} />
        <div className="grid grid-cols-2 gap-3">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-52 rounded-2xl animate-pulse" style={{ backgroundColor: 'var(--surface-muted)' }} />
          ))}
        </div>
      </div>
    );
  }

  if (error || !venue) {
    return (
      <div className="min-h-screen w-full max-w-[480px] mx-auto px-4 py-12 text-center space-y-4">
        <UtensilsCrossed className="w-12 h-12 mx-auto opacity-40" />
        <h1 className="text-xl font-bold">Заведение не найдено</h1>
        <p className="text-sm" style={{ color: 'var(--text-muted)' }}>
          {error || 'Проверьте ссылку или выберите заведение из каталога.'}
        </p>
        <Link
          to="/"
          className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl text-sm font-semibold"
          style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-fg)' }}
        >
          <ChevronLeft className="w-4 h-4" />
          К каталогу
        </Link>
      </div>
    );
  }

  return (
    <div className="min-h-screen w-full max-w-[480px] mx-auto px-4 pt-4 pb-6">
      <Toast message={toastMsg} />

      {/* Шапка */}
      <header className="space-y-3 mb-4">
        <div className="flex items-start justify-between gap-2">
          <div className="flex items-center gap-3 min-w-0">
            <div
              className="w-11 h-11 rounded-2xl flex items-center justify-center text-2xl shrink-0 overflow-hidden"
              style={{ backgroundColor: 'var(--surface-muted)' }}
            >
              {venue.logo ? (
                <img src={venue.logo} alt={venue.name} className="w-full h-full object-cover" />
              ) : (
                <span>{venue.icon_emoji || '🍽️'}</span>
              )}
            </div>
            <div className="min-w-0">
              <h1 className="text-lg font-extrabold tracking-tight uppercase leading-tight truncate">
                {venue.name}
              </h1>
              {venue.description_short && (
                <p className="text-xs truncate mt-0.5" style={{ color: 'var(--text-muted)' }}>
                  {venue.description_short}
                </p>
              )}
            </div>
          </div>

          {tableFromUrl && (
            <div
              className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-full text-xs font-semibold shrink-0"
              style={{
                backgroundColor: 'var(--surface)',
                border: '1px solid var(--border)',
              }}
            >
              <QrCode className="w-3.5 h-3.5" style={{ color: 'var(--accent)' }} />
              <span>Стол №{tableFromUrl}</span>
            </div>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {(venue.work_status_text || venue.work_hours) && (
            <div
              className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium"
              style={{
                backgroundColor: 'var(--surface)',
                border: '1px solid var(--border)',
                color: 'var(--text-muted)',
              }}
            >
              <span
                className={`w-2 h-2 rounded-full ${
                  venue.is_open_now === false
                    ? 'bg-rose-500'
                    : 'bg-emerald-500 tm-pulse-dot'
                }`}
              />
              <span>{venue.work_status_text || venue.work_hours}</span>
            </div>
          )}
          {venue.work_days && (
            <div
              className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium"
              style={{
                backgroundColor: 'var(--surface-muted)',
                color: 'var(--text-muted)',
              }}
            >
              {venue.work_days}
            </div>
          )}
        </div>

        {venue.enable_takeaway && (
          <ModeToggle mode={mode} onChange={setMode} />
        )}
      </header>

      {/* Липкая панель: поиск + категории + фильтры */}
      <div
        className="sticky top-0 z-20 -mx-4 px-4 pt-2 pb-3 space-y-2.5 backdrop-blur-md"
        style={{ backgroundColor: 'color-mix(in srgb, var(--bg) 90%, transparent)' }}
      >
        <div
          className="flex items-center gap-2 px-3.5 h-11 rounded-xl"
          style={{
            backgroundColor: 'var(--surface)',
            border: '1px solid var(--border)',
          }}
        >
          <Search className="w-4 h-4 shrink-0" style={{ color: 'var(--text-muted)' }} />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Поиск блюд и напитков..."
            className="w-full bg-transparent text-sm outline-none"
          />
          {searchQuery && (
            <button
              type="button"
              onClick={() => setSearchQuery('')}
              aria-label="Очистить поиск"
              className="p-1 opacity-70 hover:opacity-100 cursor-pointer"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </div>

        {/* Категории */}
        <div className="flex gap-2 overflow-x-auto no-scrollbar pb-0.5">
          <button
            type="button"
            onClick={() => setActiveCategoryId(null)}
            className="px-3.5 py-2 rounded-full text-xs font-semibold whitespace-nowrap shrink-0 cursor-pointer transition-all duration-200 active:scale-95"
            style={{
              backgroundColor: activeCategoryId === null ? 'var(--accent)' : 'var(--surface)',
              color: activeCategoryId === null ? 'var(--accent-fg)' : 'var(--text)',
              border: '1px solid var(--border)',
            }}
          >
            Все
          </button>
          {categories.map((cat) => {
            const active = activeCategoryId === cat.id;
            return (
              <button
                key={cat.id}
                type="button"
                onClick={() => setActiveCategoryId(cat.id)}
                className="px-3.5 py-2 rounded-full text-xs font-semibold whitespace-nowrap shrink-0 cursor-pointer transition-all duration-200 active:scale-95"
                style={{
                  backgroundColor: active ? 'var(--accent)' : 'var(--surface)',
                  color: active ? 'var(--accent-fg)' : 'var(--text)',
                  border: '1px solid var(--border)',
                }}
              >
                {cat.name}
              </button>
            );
          })}
        </div>

        {/* Чипсы-фильтры (редактируемые метки заведения) */}
        {tags.length > 0 && (
          <div className="flex gap-1.5 overflow-x-auto no-scrollbar">
            {tags.map((tag) => {
              const active = activeTagIds.includes(tag.id);
              return (
                <button
                  key={tag.id}
                  type="button"
                  onClick={() => toggleTag(tag.id)}
                  className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-full text-[11px] font-semibold whitespace-nowrap shrink-0 cursor-pointer transition-all duration-200 active:scale-95"
                  style={{
                    backgroundColor: active ? (tag.color || 'var(--accent)') : 'var(--surface)',
                    color: active
                      ? tag.color
                        ? getContrastText(tag.color)
                        : 'var(--accent-fg)'
                      : tag.color || 'var(--text-muted)',
                    border: '1px solid var(--border)',
                  }}
                >
                  {tag.emoji && <span>{tag.emoji}</span>}
                  <span>{tag.name}</span>
                </button>
              );
            })}
          </div>
        )}
      </div>

      {/* Список / Сетка меню */}
      <main
        key={`${activeCategoryId ?? 'all'}-${activeTagIds.join(',')}`}
        className="mt-3 space-y-6 tm-section-in"
      >
        {groupedSections.length === 0 ? (
          <div className="py-14 text-center space-y-2">
            <p className="text-base font-bold">Ничего не нашлось</p>
            <p className="text-xs" style={{ color: 'var(--text-muted)' }}>
              Попробуйте сбросить поиск или фильтры
            </p>
          </div>
        ) : (
          groupedSections.map((section) => (
            <section key={section.category.id} className="space-y-3">
              <h2 className="text-base font-extrabold tracking-tight">
                {section.category.name}
              </h2>

              <div
                className={
                  venue.layout === 'grid'
                    ? 'grid grid-cols-2 gap-3'
                    : 'flex flex-col gap-3'
                }
              >
                {section.items.map((item) => (
                  <MenuItemCard
                    key={item.id}
                    item={item}
                    layout={venue.layout}
                    simpleQuantity={getSimpleQuantity(item.id)}
                    onOpenSheet={setSheetItem}
                    onQuickAdd={handleQuickAdd}
                    onQuickDecrease={handleQuickDecrease}
                    onQuickIncrease={handleQuickAdd}
                  />
                ))}
              </div>
            </section>
          ))
        )}
      </main>

      <ServiceFooter venue={venue} tableFromUrl={tableFromUrl} onNotify={showToast} />

      <CartBar count={totalCount} total={totalPrice} onOpen={() => setCheckoutOpen(true)} />

      <ItemSheet
        item={sheetItem}
        isOpen={Boolean(sheetItem)}
        onClose={() => setSheetItem(null)}
        onAddToCart={handleAddFromSheet}
      />

      <CheckoutSheet
        isOpen={checkoutOpen}
        onClose={() => setCheckoutOpen(false)}
        venue={venue}
        cart={cart}
        mode={mode}
        onModeChange={setMode}
        initialTable={tableFromUrl}
        onUpdateQty={handleUpdateCartQty}
        onClearCart={() => setCart([])}
        onNotify={showToast}
      />
    </div>
  );
}
