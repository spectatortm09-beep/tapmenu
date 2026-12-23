import { useEffect, useMemo, useState } from 'react';
import { Check, Minus, Plus } from 'lucide-react';
import BottomSheet from './BottomSheet';
import { ItemBadges } from './MenuItemCard';
import { formatPrice } from '../utils/format';

export default function ItemSheet({ item, isOpen, onClose, onAddToCart }) {
  const [selectedSizeId, setSelectedSizeId] = useState(null);
  const [selectedAddonIds, setSelectedAddonIds] = useState([]);
  const [comment, setComment] = useState('');
  const [quantity, setQuantity] = useState(1);

  useEffect(() => {
    if (item && isOpen) {
      setSelectedSizeId(item.sizes && item.sizes.length > 0 ? item.sizes[0].id : null);
      setSelectedAddonIds([]);
      setComment('');
      setQuantity(1);
    }
  }, [item, isOpen]);

  const selectedSize = useMemo(() => {
    if (!item?.sizes) return null;
    return item.sizes.find((s) => s.id === selectedSizeId) || null;
  }, [item, selectedSizeId]);

  const selectedAddons = useMemo(() => {
    if (!item?.addons) return [];
    return item.addons.filter((a) => selectedAddonIds.includes(a.id));
  }, [item, selectedAddonIds]);

  const unitPrice = useMemo(() => {
    if (!item) return 0;
    const base = Number(item.price) || 0;
    const sizeDelta = selectedSize ? Number(selectedSize.price_delta) || 0 : 0;
    const addonsSum = selectedAddons.reduce((sum, a) => sum + (Number(a.price) || 0), 0);
    return base + sizeDelta + addonsSum;
  }, [item, selectedSize, selectedAddons]);

  if (!item) return null;

  const toggleAddon = (id) => {
    setSelectedAddonIds((prev) =>
      prev.includes(id) ? prev.filter((itemId) => itemId !== id) : [...prev, id]
    );
  };

  const handleConfirm = () => {
    onAddToCart({
      item,
      size: selectedSize,
      addons: selectedAddons,
      quantity,
      comment: comment.trim(),
      unitPrice,
    });
    onClose();
  };

  return (
    <BottomSheet isOpen={isOpen} onClose={onClose}>
      <div className="space-y-4">
        <div
          className="w-full aspect-square max-h-64 mx-auto overflow-hidden flex items-center justify-center"
          style={{
            backgroundColor: 'var(--surface-muted)',
            borderRadius: 'var(--radius)',
          }}
        >
          {item.image ? (
            <img src={item.image} alt={item.name} className="w-full h-full object-cover" />
          ) : (
            <span className="text-7xl select-none">{item.emoji_placeholder || '🍽️'}</span>
          )}
        </div>

        <div>
          <div className="flex items-start justify-between gap-3">
            <h2 className="text-xl font-extrabold leading-tight">{item.name}</h2>
            {item.weight && (
              <span
                className="text-xs font-medium px-2.5 py-1 rounded-lg shrink-0"
                style={{ backgroundColor: 'var(--surface-muted)', color: 'var(--text-muted)' }}
              >
                {item.weight}
              </span>
            )}
          </div>
          {item.description && (
            <p className="text-sm mt-2 leading-relaxed" style={{ color: 'var(--text-muted)' }}>
              {item.description}
            </p>
          )}
          <div className="mt-2">
            <ItemBadges item={item} />
          </div>
        </div>

        {item.sizes && item.sizes.length > 0 && (
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider mb-2" style={{ color: 'var(--text-muted)' }}>
              Размер
            </p>
            <div className="flex flex-wrap gap-2">
              {item.sizes.map((size) => {
                const active = size.id === selectedSizeId;
                return (
                  <button
                    key={size.id}
                    type="button"
                    onClick={() => setSelectedSizeId(size.id)}
                    className="px-3.5 py-2.5 rounded-xl text-sm font-semibold transition-all duration-150 active:scale-95 cursor-pointer"
                    style={{
                      backgroundColor: active ? 'var(--accent)' : 'var(--surface-muted)',
                      color: active ? 'var(--accent-fg)' : 'var(--text)',
                    }}
                  >
                    {size.label}
                    {Number(size.price_delta) > 0 && ` (+${formatPrice(size.price_delta)})`}
                  </button>
                );
              })}
            </div>
          </div>
        )}

        {item.addons && item.addons.length > 0 && (
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider mb-2" style={{ color: 'var(--text-muted)' }}>
              Добавки
            </p>
            <div className="space-y-2">
              {item.addons.map((addon) => {
                const checked = selectedAddonIds.includes(addon.id);
                return (
                  <button
                    key={addon.id}
                    type="button"
                    onClick={() => toggleAddon(addon.id)}
                    className="w-full flex items-center justify-between px-3.5 py-3 rounded-xl text-sm transition-all duration-150 active:scale-[0.985] cursor-pointer"
                    style={{
                      backgroundColor: 'var(--surface-muted)',
                      border: checked ? '1.5px solid var(--accent)' : '1.5px solid transparent',
                    }}
                  >
                    <span className="font-medium">{addon.label}</span>
                    <span className="flex items-center gap-2.5">
                      <span className="font-semibold" style={{ color: 'var(--text-muted)' }}>
                        +{formatPrice(addon.price)}
                      </span>
                      <span
                        className="w-5 h-5 rounded-md flex items-center justify-center"
                        style={{
                          backgroundColor: checked ? 'var(--accent)' : 'var(--surface)',
                          color: checked ? 'var(--accent-fg)' : 'transparent',
                          border: checked ? 'none' : '1px solid var(--border)',
                        }}
                      >
                        <Check className="w-3.5 h-3.5 stroke-[3]" />
                      </span>
                    </span>
                  </button>
                );
              })}
            </div>
          </div>
        )}

        <div>
          <label
            className="block text-xs font-semibold uppercase tracking-wider mb-2"
            style={{ color: 'var(--text-muted)' }}
          >
            Комментарий для кухни
          </label>
          <textarea
            rows={2}
            value={comment}
            onChange={(e) => setComment(e.target.value)}
            placeholder="Например: без лука, погорячее"
            className="w-full px-3.5 py-2.5 rounded-xl text-sm outline-none resize-none"
            style={{
              backgroundColor: 'var(--surface-muted)',
              color: 'var(--text)',
              border: '1px solid var(--border)',
            }}
          />
        </div>

        <div className="flex items-center gap-3 pt-2">
          <div
            className="flex items-center rounded-xl overflow-hidden shrink-0"
            style={{ backgroundColor: 'var(--surface-muted)' }}
          >
            <button
              type="button"
              onClick={() => setQuantity((q) => Math.max(1, q - 1))}
              aria-label="Уменьшить"
              className="min-w-[44px] min-h-[44px] flex items-center justify-center cursor-pointer"
            >
              <Minus className="w-4 h-4" />
            </button>
            <span className="w-7 text-center text-sm font-bold">{quantity}</span>
            <button
              type="button"
              onClick={() => setQuantity((q) => Math.min(99, q + 1))}
              aria-label="Увеличить"
              className="min-w-[44px] min-h-[44px] flex items-center justify-center cursor-pointer"
            >
              <Plus className="w-4 h-4" />
            </button>
          </div>

          <button
            type="button"
            onClick={handleConfirm}
            className="flex-1 min-h-[44px] px-4 rounded-xl text-sm font-bold cursor-pointer active:scale-[0.99] transition-transform"
            style={{
              backgroundColor: 'var(--accent)',
              color: 'var(--accent-fg)',
            }}
          >
            Добавить • {formatPrice(unitPrice * quantity)}
          </button>
        </div>
      </div>
    </BottomSheet>
  );
}
