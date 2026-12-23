import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, QrCode, Utensils } from 'lucide-react';
import { api } from '../api';

const THEME_LABELS = {
  craft: 'Крафт',
  street: 'Стритфуд',
  lounge: 'Лаундж',
};

export default function CatalogPage() {
  const [venues, setVenues] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', 'craft');
    api
      .getVenues()
      .then(setVenues)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="min-h-screen w-full max-w-[480px] mx-auto px-4 py-6 flex flex-col">
      <header className="mb-6">
        <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-semibold mb-3 bg-[#EFEAE1] text-[#756B62]">
          <QrCode className="w-3.5 h-3.5 text-[#C26D44]" />
          <span>TapMenu • QR-меню для заведений</span>
        </div>
        <h1 className="text-2xl font-extrabold tracking-tight text-[#1F1B18]">
          Выберите заведение
        </h1>
        <p className="text-sm text-[#756B62] mt-1">
          Один движок — разные темы, раскладки и настройки для каждого кафе.
        </p>
      </header>

      {loading && (
        <div className="space-y-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-28 rounded-[18px] bg-white/70 animate-pulse" />
          ))}
        </div>
      )}

      {error && (
        <div className="p-4 rounded-2xl bg-red-50 text-red-700 text-sm">{error}</div>
      )}

      {!loading && !error && (
        <div className="space-y-3 flex-1">
          {venues.map((v) => (
            <Link
              key={v.id}
              to={`/${v.slug}?table=4`}
              className="block p-4 rounded-[18px] bg-white border border-black/5 shadow-sm hover:shadow-md transition-shadow"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-center gap-3 min-w-0">
                  <div className="w-12 h-12 rounded-2xl bg-[#FAF7F2] flex items-center justify-center text-2xl shrink-0 overflow-hidden">
                    {v.logo ? (
                      <img src={v.logo} alt={v.name} className="w-full h-full object-cover" />
                    ) : (
                      <span>{v.icon_emoji || '🍽️'}</span>
                    )}
                  </div>
                  <div className="min-w-0">
                    <h2 className="text-base font-extrabold text-[#1F1B18] truncate">
                      {v.name}
                    </h2>
                    {v.description_short && (
                      <p className="text-xs text-[#756B62] truncate mt-0.5">
                        {v.description_short}
                      </p>
                    )}
                    <div className="flex flex-wrap items-center gap-1.5 mt-2">
                      <span className="text-[11px] font-semibold px-2 py-0.5 rounded-md bg-[#EFEAE1] text-[#756B62]">
                        {THEME_LABELS[v.theme] || v.theme}
                      </span>
                      <span className="text-[11px] font-semibold px-2 py-0.5 rounded-md bg-[#EFEAE1] text-[#756B62]">
                        {v.layout === 'grid' ? 'Сетка' : 'Список'}
                      </span>
                      {(v.work_status_text || v.work_hours) && (
                        <span className="inline-flex items-center gap-1 text-[11px] font-medium px-2 py-0.5 rounded-md bg-[#FAF7F2] text-[#756B62]">
                          <span
                            className={`w-1.5 h-1.5 rounded-full ${
                              v.is_open_now === false ? 'bg-rose-500' : 'bg-emerald-500'
                            }`}
                          />
                          {v.work_status_text || v.work_hours}
                        </span>
                      )}
                    </div>
                  </div>
                </div>

                <div
                  className="w-9 h-9 rounded-full flex items-center justify-center shrink-0 text-white"
                  style={{ backgroundColor: v.accent_color || '#C26D44' }}
                >
                  <ArrowRight className="w-4 h-4" />
                </div>
              </div>
            </Link>
          ))}

          {venues.length === 0 && (
            <div className="py-12 text-center text-sm text-[#756B62]">
              <Utensils className="w-8 h-8 mx-auto mb-2 opacity-40" />
              Пока нет активных заведений.
            </div>
          )}
        </div>
      )}

      <footer className="pt-6 text-center text-xs text-[#756B62]">
        <a href="/admin/" className="underline hover:opacity-80">
          Вход в панель управления (Админка)
        </a>
      </footer>
    </div>
  );
}
