import { useState } from 'react';
import { BellRing, Check, Copy, ExternalLink, Wifi } from 'lucide-react';
import BottomSheet from './BottomSheet';
import { api } from '../api';

export default function ServiceFooter({ venue, tableFromUrl, onNotify }) {
  const [wifiOpen, setWifiOpen] = useState(false);
  const [waiterOpen, setWaiterOpen] = useState(false);
  const [waiterTable, setWaiterTable] = useState(tableFromUrl || '');
  const [calling, setCalling] = useState(false);
  const [copied, setCopied] = useState(false);

  const showWifi = venue.enable_wifi && venue.wifi_ssid;
  const showReviews = venue.enable_reviews && (venue.yandex_maps_url || venue.gis_url);
  const showAny = venue.enable_waiter_call || showWifi || showReviews;

  if (!showAny) return null;

  const sendWaiterCall = async (tableValue) => {
    setCalling(true);
    try {
      await api.callWaiter(venue.slug, tableValue);
      setWaiterOpen(false);
      onNotify?.(
        tableValue
          ? `Официант уже спешит к столу №${tableValue}!`
          : 'Официант уже спешит к вам!'
      );
    } catch (err) {
      onNotify?.(err.message || 'Не удалось вызвать официанта');
    } finally {
      setCalling(false);
    }
  };

  const handleWaiterClick = () => {
    if (tableFromUrl) {
      sendWaiterCall(tableFromUrl);
    } else {
      setWaiterOpen(true);
    }
  };

  const handleCopyWifi = async () => {
    const pwd = venue.wifi_password || '';
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        await navigator.clipboard.writeText(pwd);
      } else {
        throw new Error('Clipboard API unavailable');
      }
    } catch {
      const textarea = document.createElement('textarea');
      textarea.value = pwd;
      textarea.style.position = 'fixed';
      textarea.style.opacity = '0';
      document.body.appendChild(textarea);
      textarea.select();
      try {
        document.execCommand('copy');
      } finally {
        document.body.removeChild(textarea);
      }
    }
    setCopied(true);
    onNotify?.('Пароль от Wi-Fi скопирован');
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <footer className="mt-8 pt-5 pb-28 space-y-3" style={{ borderTop: '1px solid var(--border)' }}>
      <div className="grid grid-cols-2 gap-2.5">
        {venue.enable_waiter_call && (
          <button
            type="button"
            disabled={calling}
            onClick={handleWaiterClick}
            className="flex items-center justify-center gap-2 min-h-[46px] px-3 rounded-xl text-sm font-semibold cursor-pointer active:scale-[0.98] transition-transform"
            style={{
              backgroundColor: 'var(--surface)',
              border: '1px solid var(--border)',
              color: 'var(--text)',
            }}
          >
            <BellRing className="w-4 h-4" style={{ color: 'var(--accent)' }} />
            <span>{calling ? 'Вызываем...' : 'Официант'}</span>
          </button>
        )}

        {showWifi && (
          <button
            type="button"
            onClick={() => setWifiOpen(true)}
            className="flex items-center justify-center gap-2 min-h-[46px] px-3 rounded-xl text-sm font-semibold cursor-pointer active:scale-[0.98] transition-transform"
            style={{
              backgroundColor: 'var(--surface)',
              border: '1px solid var(--border)',
              color: 'var(--text)',
            }}
          >
            <Wifi className="w-4 h-4" style={{ color: 'var(--accent)' }} />
            <span>Wi-Fi</span>
          </button>
        )}
      </div>

      {showReviews && (
        <div className="flex flex-wrap gap-2">
          {venue.yandex_maps_url && (
            <a
              href={venue.yandex_maps_url}
              target="_blank"
              rel="noreferrer"
              className="flex-1 min-w-[140px] flex items-center justify-center gap-1.5 min-h-[42px] px-3 rounded-xl text-xs font-semibold"
              style={{
                backgroundColor: 'var(--surface-muted)',
                color: 'var(--text)',
              }}
            >
              <span>Отзыв в Яндекс Картах</span>
              <ExternalLink className="w-3.5 h-3.5 opacity-70" />
            </a>
          )}
          {venue.gis_url && (
            <a
              href={venue.gis_url}
              target="_blank"
              rel="noreferrer"
              className="flex-1 min-w-[140px] flex items-center justify-center gap-1.5 min-h-[42px] px-3 rounded-xl text-xs font-semibold"
              style={{
                backgroundColor: 'var(--surface-muted)',
                color: 'var(--text)',
              }}
            >
              <span>Отзыв в 2ГИС</span>
              <ExternalLink className="w-3.5 h-3.5 opacity-70" />
            </a>
          )}
        </div>
      )}

      <BottomSheet isOpen={wifiOpen} onClose={() => setWifiOpen(false)} title="Гостевой Wi-Fi">
        <div className="space-y-4">
          <div className="p-3.5 rounded-xl space-y-2" style={{ backgroundColor: 'var(--surface-muted)' }}>
            <div>
              <div className="text-xs" style={{ color: 'var(--text-muted)' }}>
                Сеть (SSID)
              </div>
              <div className="text-base font-bold">{venue.wifi_ssid}</div>
            </div>
            {venue.wifi_password && (
              <div>
                <div className="text-xs" style={{ color: 'var(--text-muted)' }}>
                  Пароль
                </div>
                <div className="text-base font-mono font-bold">{venue.wifi_password}</div>
              </div>
            )}
          </div>

          {venue.wifi_password && (
            <button
              type="button"
              onClick={handleCopyWifi}
              className="w-full min-h-[46px] rounded-xl text-sm font-bold flex items-center justify-center gap-2 cursor-pointer"
              style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-fg)' }}
            >
              {copied ? <Check className="w-4 h-4" /> : <Copy className="w-4 h-4" />}
              <span>{copied ? 'Скопировано!' : 'Скопировать пароль'}</span>
            </button>
          )}
        </div>
      </BottomSheet>

      <BottomSheet
        isOpen={waiterOpen}
        onClose={() => setWaiterOpen(false)}
        title="Вызов официанта"
      >
        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendWaiterCall(waiterTable.trim());
          }}
          className="space-y-4"
        >
          <div>
            <label className="block text-xs font-semibold mb-1.5" style={{ color: 'var(--text-muted)' }}>
              Номер вашего столика
            </label>
            <input
              type="text"
              value={waiterTable}
              onChange={(e) => setWaiterTable(e.target.value)}
              placeholder="Например: 4"
              className="w-full px-3.5 py-3 rounded-xl text-sm outline-none"
              style={{
                backgroundColor: 'var(--surface-muted)',
                color: 'var(--text)',
                border: '1px solid var(--border)',
              }}
            />
          </div>
          <button
            type="submit"
            disabled={calling}
            className="w-full min-h-[46px] rounded-xl text-sm font-bold cursor-pointer disabled:opacity-60"
            style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-fg)' }}
          >
            {calling ? 'Отправляем...' : 'Позвать официанта'}
          </button>
        </form>
      </BottomSheet>
    </footer>
  );
}
