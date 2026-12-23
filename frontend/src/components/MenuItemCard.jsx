import { Minus, Plus } from 'lucide-react';
import { formatPrice } from '../utils/format';

export function ItemBadges({ item }) {
  const tags = item.tags || [];
  if (tags.length === 0) return null;

  return (
    <div className="flex flex-wrap gap-1 mt-1">
      {tags.map((tag) => (
        <span
          key={tag.id}
          className="inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded-md text-[10px] font-medium"
          style={{
            backgroundColor: tag.color
              ? `color-mix(in srgb, ${tag.color} 14%, transparent)`
              : 'var(--surface-muted)',
            color: tag.color || 'var(--text-muted)',
          }}
        >
          {tag.emoji && <span>{tag.emoji}</span>}
          <span>{tag.name}</span>
        </span>
      ))}
    </div>
  );
}

function QuantityControl({ quantity, onAdd, onDecrease, onIncrease, compact = false }) {
  if (quantity > 0) {
    return (
      <div
        className="inline-flex items-center rounded-xl overflow-hidden shrink-0 tm-pop"
        style={{
          backgroundColor: 'var(--accent)',
          color: 'var(--accent-fg)',
        }}
        onClick={(e) => e.stopPropagation()}
      >
        <button
          type="button"
          onClick={onDecrease}
          aria-label="Уменьшить количество"
          className="min-w-[40px] min-h-[40px] flex items-center justify-center cursor-pointer active:scale-90 transition-transform duration-150"
        >
          <Minus className="w-4 h-4 stroke-[2.5]" />
        </button>
        <span key={quantity} className="px-1.5 text-sm font-bold min-w-[20px] text-center tm-pop">
          {quantity}
        </span>
        <button
          type="button"
          onClick={onIncrease}
          aria-label="Увеличить количество"
          className="min-w-[40px] min-h-[40px] flex items-center justify-center cursor-pointer active:scale-90 transition-transform duration-150"
        >
          <Plus className="w-4 h-4 stroke-[2.5]" />
        </button>
      </div>
    );
  }

  return (
    <button
      type="button"
      onClick={(e) => {
        e.stopPropagation();
        onAdd();
      }}
      aria-label="Добавить в корзину"
      className={`min-w-[40px] min-h-[40px] flex items-center justify-center shrink-0 cursor-pointer active:scale-95 transition-transform ${
        compact ? 'rounded-full' : 'rounded-xl'
      }`}
      style={{
        backgroundColor: 'var(--accent)',
        color: 'var(--accent-fg)',
      }}
    >
      <Plus className="w-5 h-5 stroke-[2.5]" />
    </button>
  );
}

export default function MenuItemCard({
  item,
  layout,
  simpleQuantity,
  onOpenSheet,
  onQuickAdd,
  onQuickDecrease,
  onQuickIncrease,
}) {
  const hasOptions = (item.sizes && item.sizes.length > 0) || (item.addons && item.addons.length > 0);
  const outOfStock = !item.in_stock;

  const handleAddClick = () => {
    if (outOfStock) return;
    if (hasOptions) {
      onOpenSheet(item);
    } else {
      onQuickAdd(item);
    }
  };

  if (layout === 'list') {
    return (
      <div
        onClick={() => !outOfStock && onOpenSheet(item)}
        className={`flex gap-3 p-3 transition-all duration-150 ${
          outOfStock ? 'opacity-55 cursor-not-allowed' : 'cursor-pointer active:scale-[0.985]'
        }`}
        style={{
          backgroundColor: 'var(--surface)',
          borderRadius: 'var(--radius)',
          border: '1px solid var(--border)',
          boxShadow: 'var(--shadow)',
        }}
      >
        <div
          className="relative w-24 h-24 aspect-square shrink-0 overflow-hidden flex items-center justify-center"
          style={{
            backgroundColor: 'var(--surface-muted)',
            borderRadius: 'calc(var(--radius) - 4px)',
          }}
        >
          {item.image ? (
            <img
              src={item.image}
              alt={item.name}
              className="w-full h-full object-cover"
              loading="lazy"
            />
          ) : (
            <span className="text-4xl select-none">{item.emoji_placeholder || '🍽️'}</span>
          )}
          {outOfStock && (
            <div className="absolute inset-0 bg-black/45 flex items-center justify-center p-1 text-center">
              <span className="text-[10px] font-semibold text-white leading-tight">
                Нет в наличии
              </span>
            </div>
          )}
        </div>

        <div className="flex-1 min-w-0 flex flex-col justify-between">
          <div>
            <h3 className="text-[15px] font-bold leading-snug line-clamp-2">{item.name}</h3>
            {item.description && (
              <p
                className="text-xs mt-1 leading-relaxed line-clamp-2"
                style={{ color: 'var(--text-muted)' }}
              >
                {item.description}
              </p>
            )}
            <ItemBadges item={item} />
          </div>

          <div className="flex items-center justify-between gap-2 mt-2">
            <div className="flex items-baseline gap-2 min-w-0">
              {item.weight && (
                <span
                  className="text-[11px] font-medium px-2 py-0.5 rounded-md shrink-0"
                  style={{
                    backgroundColor: 'var(--surface-muted)',
                    color: 'var(--text-muted)',
                  }}
                >
                  {item.weight}
                </span>
              )}
              <span className="text-[15px] font-bold">{formatPrice(item.price)}</span>
            </div>

            {!outOfStock ? (
              <QuantityControl
                quantity={hasOptions ? 0 : simpleQuantity}
                onAdd={handleAddClick}
                onDecrease={() => onQuickDecrease(item)}
                onIncrease={() => onQuickIncrease(item)}
              />
            ) : (
              <span
                className="text-[11px] font-semibold px-2.5 py-1 rounded-lg"
                style={{ backgroundColor: 'var(--surface-muted)', color: 'var(--text-muted)' }}
              >
                Стоп
              </span>
            )}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div
      onClick={() => !outOfStock && onOpenSheet(item)}
      className={`flex flex-col p-2.5 transition-all duration-150 ${
        outOfStock ? 'opacity-55 cursor-not-allowed' : 'cursor-pointer active:scale-[0.98]'
      }`}
      style={{
        backgroundColor: 'var(--surface)',
        borderRadius: 'var(--radius)',
        border: '1px solid var(--border)',
        boxShadow: 'var(--shadow)',
      }}
    >
      <div
        className="relative w-full aspect-square overflow-hidden flex items-center justify-center mb-2.5"
        style={{
          backgroundColor: 'var(--surface-muted)',
          borderRadius: 'calc(var(--radius) - 4px)',
        }}
      >
        {item.image ? (
          <img
            src={item.image}
            alt={item.name}
            className="w-full h-full object-cover"
            loading="lazy"
          />
        ) : (
          <span className="text-5xl select-none">{item.emoji_placeholder || '🍽️'}</span>
        )}
        {outOfStock && (
          <div className="absolute inset-0 bg-black/45 flex items-center justify-center p-2 text-center">
            <span className="text-xs font-semibold text-white">Нет в наличии</span>
          </div>
        )}
      </div>

      <div className="flex-1 flex flex-col justify-between px-0.5">
        <div>
          <h3 className="text-[14px] font-bold leading-snug line-clamp-2">{item.name}</h3>
          {item.weight && (
            <p className="text-xs mt-0.5" style={{ color: 'var(--text-muted)' }}>
              {item.weight}
            </p>
          )}
          <ItemBadges item={item} />
        </div>

        <div className="flex items-center justify-between gap-1.5 mt-3">
          <span className="text-[15px] font-bold">{formatPrice(item.price)}</span>

          {!outOfStock && (
            <QuantityControl
              compact
              quantity={hasOptions ? 0 : simpleQuantity}
              onAdd={handleAddClick}
              onDecrease={() => onQuickDecrease(item)}
              onIncrease={() => onQuickIncrease(item)}
            />
          )}
        </div>
      </div>
    </div>
  );
}
