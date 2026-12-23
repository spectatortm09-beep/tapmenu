import { useEffect, useState } from 'react';
import { X } from 'lucide-react';

export default function BottomSheet({ isOpen, onClose, title, children }) {
  const [rendered, setRendered] = useState(isOpen);
  const [closing, setClosing] = useState(false);

  useEffect(() => {
    if (isOpen) {
      setRendered(true);
      setClosing(false);
      return undefined;
    }
    if (rendered) {
      setClosing(true);
      const timer = setTimeout(() => {
        setRendered(false);
        setClosing(false);
      }, 220);
      return () => clearTimeout(timer);
    }
    return undefined;
  }, [isOpen, rendered]);

  useEffect(() => {
    if (!rendered) return;
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';

    const onKeyDown = (e) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKeyDown);

    return () => {
      document.body.style.overflow = prevOverflow;
      window.removeEventListener('keydown', onKeyDown);
    };
  }, [rendered, onClose]);

  if (!rendered) return null;

  return (
    <div
      className={`fixed inset-0 z-50 flex items-end justify-center bg-black/55 backdrop-blur-[2px] ${
        closing ? 'tm-backdrop-out' : 'tm-backdrop-in'
      }`}
      onClick={onClose}
    >
      <div
        className={`w-full max-w-[480px] max-h-[90vh] flex flex-col overflow-hidden shadow-2xl ${
          closing ? 'tm-sheet-out' : 'tm-sheet-in'
        }`}
        style={{
          backgroundColor: 'var(--surface)',
          color: 'var(--text)',
          borderTopLeftRadius: '22px',
          borderTopRightRadius: '22px',
          borderTop: '1px solid var(--border)',
        }}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between px-4 pt-3 pb-2 shrink-0">
          <div className="w-9" />
          <div
            className="w-10 h-1 rounded-full opacity-30"
            style={{ backgroundColor: 'var(--text-muted)' }}
          />
          <button
            type="button"
            onClick={onClose}
            aria-label="Закрыть"
            className="w-9 h-9 rounded-full flex items-center justify-center transition-all duration-150 hover:opacity-80 active:scale-90 cursor-pointer"
            style={{ backgroundColor: 'var(--surface-muted)', color: 'var(--text)' }}
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {title && (
          <div className="px-5 pb-3 shrink-0">
            <h2 className="text-lg font-bold tracking-tight">{title}</h2>
          </div>
        )}

        <div className="overflow-y-auto no-scrollbar px-5 pb-6">{children}</div>
      </div>
    </div>
  );
}
