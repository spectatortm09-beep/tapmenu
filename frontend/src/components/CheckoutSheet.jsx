import { useEffect, useState } from 'react';
import { CheckCircle2, Minus, Plus, Trash2 } from 'lucide-react';
import BottomSheet from './BottomSheet';
import ModeToggle from './ModeToggle';
import { api } from '../api';
import { formatPrice } from '../utils/format';

const PICKUP_PRESETS = ['Через 15 мин', 'Через 30 мин', 'Через 1 час'];

export default function CheckoutSheet({
  isOpen,
  onClose,
  venue,
  cart,
  mode,
  onModeChange,
  initialTable,
  onUpdateQty,
  onClearCart,
  onNotify,
}) {
  const [tableNumber, setTableNumber] = useState(initialTable || '');
  const [pickupTime, setPickupTime] = useState('Через 20 мин');
  const [customerName, setCustomerName] = useState('');
  const [customerPhone, setCustomerPhone] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [orderResult, setOrderResult] = useState(null);

  useEffect(() => {
    if (isOpen) {
      setError('');
      if (initialTable && !tableNumber) {
        setTableNumber(initialTable);
      }
    } else {
      setOrderResult(null);
    }
  }, [isOpen, initialTable]);

  const total = cart.reduce((sum, entry) => sum + entry.unitPrice * entry.quantity, 0);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (mode === 'dine_in' && !tableNumber.trim()) {
      setError('Укажите номер столика.');
      return;
    }

    setSubmitting(true);
    try {
      const payload = {
        mode,
        table_number: mode === 'dine_in' ? tableNumber.trim() : '',
        pickup_time: mode === 'takeaway' ? pickupTime.trim() : '',
        customer_name: customerName.trim(),
        customer_phone: customerPhone.trim(),
        items: cart.map((entry) => ({
          item_id: entry.itemId,
          size_id: entry.size?.id ?? null,
          addon_ids: (entry.addons || []).map((a) => a.id),
          quantity: entry.quantity,
          comment: entry.comment || '',
        })),
      };

      const res = await api.createOrder(venue.slug, payload);
      setOrderResult(res);
      onClearCart();
      onNotify?.(`Заказ #${res.order_number} отправлен!`);
    } catch (err) {
      setError(err.message || 'Не удалось оформить заказ.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <BottomSheet
      isOpen={isOpen}
      onClose={onClose}
      title={orderResult ? 'Заказ принят!' : 'Ваш заказ'}
    >
      {orderResult ? (
        <div className="py-6 text-center space-y-4">
          <div className="flex justify-center">
            <CheckCircle2 className="w-16 h-16" style={{ color: 'var(--accent)' }} />
          </div>
          <div>
            <p className="text-2xl font-extrabold">Заказ #{orderResult.order_number}</p>
            <p className="text-sm mt-1" style={{ color: 'var(--text-muted)' }}>
              Сумма: <strong style={{ color: 'var(--text)' }}>{formatPrice(orderResult.total_price)}</strong>
            </p>
            <p className="text-xs mt-3 leading-relaxed" style={{ color: 'var(--text-muted)' }}>
              Мы уже передали ваш заказ на кухню.
              {orderResult.demo_telegram && ' (Демо-режим: уведомление выведено в консоль сервера)'}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="w-full min-h-[46px] rounded-xl font-bold text-sm cursor-pointer"
            style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-fg)' }}
          >
            Вернуться в меню
          </button>
        </div>
      ) : cart.length === 0 ? (
        <div className="py-10 text-center space-y-2">
          <p className="text-base font-semibold">Корзина пока пустая</p>
          <p className="text-sm" style={{ color: 'var(--text-muted)' }}>
            Добавьте блюда или напитки из меню
          </p>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-muted)' }}>
              Позиции
            </span>
            <button
              type="button"
              onClick={onClearCart}
              className="inline-flex items-center gap-1 text-xs font-medium opacity-75 hover:opacity-100 cursor-pointer"
              style={{ color: 'var(--text-muted)' }}
            >
              <Trash2 className="w-3.5 h-3.5" />
              Очистить
            </button>
          </div>

          <div className="space-y-2.5">
            {cart.map((entry) => (
              <div
                key={entry.key}
                className="flex items-center justify-between gap-3 p-3 rounded-xl"
                style={{ backgroundColor: 'var(--surface-muted)' }}
              >
                <div className="min-w-0 flex-1">
                  <div className="text-sm font-bold leading-snug">{entry.name}</div>
                  {entry.size && (
                    <div className="text-xs mt-0.5" style={{ color: 'var(--text-muted)' }}>
                      Размер: {entry.size.label}
                    </div>
                  )}
                  {entry.addons && entry.addons.length > 0 && (
                    <div className="text-xs mt-0.5" style={{ color: 'var(--text-muted)' }}>
                      + {entry.addons.map((a) => a.label).join(', ')}
                    </div>
                  )}
                  {entry.comment && (
                    <div className="text-xs italic mt-0.5" style={{ color: 'var(--text-muted)' }}>
                      «{entry.comment}»
                    </div>
                  )}
                  <div className="text-xs font-bold mt-1">
                    {formatPrice(entry.unitPrice * entry.quantity)}
                  </div>
                </div>

                <div
                  className="flex items-center rounded-xl overflow-hidden shrink-0"
                  style={{ backgroundColor: 'var(--surface)' }}
                >
                  <button
                    type="button"
                    onClick={() => onUpdateQty(entry.key, entry.quantity - 1)}
                    aria-label="Уменьшить"
                    className="min-w-[40px] min-h-[40px] flex items-center justify-center cursor-pointer"
                  >
                    <Minus className="w-4 h-4" />
                  </button>
                  <span className="w-6 text-center text-sm font-bold">{entry.quantity}</span>
                  <button
                    type="button"
                    onClick={() => onUpdateQty(entry.key, entry.quantity + 1)}
                    aria-label="Увеличить"
                    className="min-w-[40px] min-h-[40px] flex items-center justify-center cursor-pointer"
                  >
                    <Plus className="w-4 h-4" />
                  </button>
                </div>
              </div>
            ))}
          </div>

          {venue.enable_takeaway && (
            <ModeToggle
              mode={mode}
              onChange={onModeChange}
              roundedClass="rounded-xl"
              innerRoundedClass="rounded-lg"
              pyClass="py-2.5"
            />
          )}

          {mode === 'dine_in' ? (
            <div>
              <label className="block text-xs font-semibold mb-1.5" style={{ color: 'var(--text-muted)' }}>
                Номер столика *
              </label>
              <input
                type="text"
                value={tableNumber}
                onChange={(e) => setTableNumber(e.target.value)}
                placeholder="Например: 4"
                className="w-full px-3.5 py-3 rounded-xl text-sm outline-none"
                style={{
                  backgroundColor: 'var(--surface-muted)',
                  color: 'var(--text)',
                  border: '1px solid var(--border)',
                }}
              />
            </div>
          ) : (
            <div className="space-y-2">
              <label className="block text-xs font-semibold" style={{ color: 'var(--text-muted)' }}>
                Время самовывоза
              </label>
              <div className="flex flex-wrap gap-1.5">
                {PICKUP_PRESETS.map((preset) => (
                  <button
                    key={preset}
                    type="button"
                    onClick={() => setPickupTime(preset)}
                    className="px-3 py-1.5 rounded-lg text-xs font-semibold cursor-pointer"
                    style={{
                      backgroundColor: pickupTime === preset ? 'var(--accent)' : 'var(--surface-muted)',
                      color: pickupTime === preset ? 'var(--accent-fg)' : 'var(--text)',
                    }}
                  >
                    {preset}
                  </button>
                ))}
              </div>
              <input
                type="text"
                value={pickupTime}
                onChange={(e) => setPickupTime(e.target.value)}
                placeholder="Или укажите точное время"
                className="w-full px-3.5 py-3 rounded-xl text-sm outline-none"
                style={{
                  backgroundColor: 'var(--surface-muted)',
                  color: 'var(--text)',
                  border: '1px solid var(--border)',
                }}
              />
            </div>
          )}

          <div className="grid grid-cols-2 gap-2.5">
            <div>
              <label className="block text-xs font-semibold mb-1.5" style={{ color: 'var(--text-muted)' }}>
                Имя
              </label>
              <input
                type="text"
                value={customerName}
                onChange={(e) => setCustomerName(e.target.value)}
                placeholder="Как к вам обращаться"
                className="w-full px-3 py-3 rounded-xl text-sm outline-none"
                style={{
                  backgroundColor: 'var(--surface-muted)',
                  color: 'var(--text)',
                  border: '1px solid var(--border)',
                }}
              />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1.5" style={{ color: 'var(--text-muted)' }}>
                Телефон
              </label>
              <input
                type="tel"
                value={customerPhone}
                onChange={(e) => setCustomerPhone(e.target.value)}
                placeholder="+7..."
                className="w-full px-3 py-3 rounded-xl text-sm outline-none"
                style={{
                  backgroundColor: 'var(--surface-muted)',
                  color: 'var(--text)',
                  border: '1px solid var(--border)',
                }}
              />
            </div>
          </div>

          {error && (
            <p className="text-xs font-medium text-red-500">{error}</p>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full min-h-[48px] rounded-xl text-sm font-bold cursor-pointer disabled:opacity-60 active:scale-[0.99] transition-transform"
            style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-fg)' }}
          >
            {submitting ? 'Отправляем...' : `Отправить заказ • ${formatPrice(total)}`}
          </button>
        </form>
      )}
    </BottomSheet>
  );
}
