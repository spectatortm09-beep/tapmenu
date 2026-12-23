import { useEffect, useState } from 'react';

export default function Toast({ message }) {
  const [shownMessage, setShownMessage] = useState(message);
  const [closing, setClosing] = useState(false);

  useEffect(() => {
    if (message) {
      setShownMessage(message);
      setClosing(false);
      return undefined;
    }
    if (shownMessage) {
      setClosing(true);
      const timer = setTimeout(() => {
        setShownMessage('');
        setClosing(false);
      }, 210);
      return () => clearTimeout(timer);
    }
    return undefined;
  }, [message, shownMessage]);

  if (!shownMessage) return null;

  return (
    <div
      className={`fixed top-4 left-1/2 z-[60] w-[calc(100%-32px)] max-w-[448px] pointer-events-none ${
        closing ? 'tm-toast-out' : 'tm-toast-in'
      }`}
    >
      <div
        className="px-4 py-3 rounded-2xl text-sm font-medium shadow-lg text-center"
        style={{
          backgroundColor: 'var(--text)',
          color: 'var(--bg)',
        }}
      >
        {shownMessage}
      </div>
    </div>
  );
}
