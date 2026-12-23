import { ArrowRight, ShoppingBag } from 'lucide-react';
import { formatPrice } from '../utils/format';

function pluralizeItems(count) {
  const mod10 = count % 10;
  const mod100 = count % 100;
  if (mod10 === 1 && mod100 !== 11) return `${count} товар`;
  if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)) return `${count} товара`;
  return `${count} товаров`;
}

export default function CartBar({ count, total, onOpen }) {
  if (count <= 0) return null;

  return (
    <div className="fixed bottom-4 left-0 right-0 z-30 flex justify-center px-4 pointer-events-none tm-cart-in">
      <button
        type="button"
        onClick={onOpen}
        className="w-full max-w-[448px] pointer-events-auto flex items-center justify-between px-4 py-3.5 rounded-2xl shadow-xl cursor-pointer active:scale-[0.98] transition-transform duration-150"
        style={{
          backgroundColor: 'var(--accent)',
          color: 'var(--accent-fg)',
        }}
      >
        <div className="flex items-center gap-3">
          <ShoppingBag className="w-5 h-5 shrink-0" />
          <div className="text-left leading-tight">
            <div className="text-xs opacity-90">В корзине: {pluralizeItems(count)}</div>
            <div key={total} className="text-base font-extrabold tm-pop">
              {formatPrice(total)}
            </div>
          </div>
        </div>

        <div className="flex items-center gap-1.5 text-sm font-bold">
          <span>Оформить заказ</span>
          <ArrowRight className="w-4 h-4" />
        </div>
      </button>
    </div>
  );
}
