export default function ModeToggle({ mode, onChange, roundedClass = 'rounded-2xl', innerRoundedClass = 'rounded-xl', pyClass = 'py-2' }) {
  const isTakeaway = mode === 'takeaway';

  return (
    <div
      className={`relative grid grid-cols-2 p-1 ${roundedClass} select-none`}
      style={{ backgroundColor: 'var(--surface-muted)' }}
    >
      <div
        aria-hidden="true"
        className={`absolute top-1 bottom-1 left-1 w-[calc(50%-4px)] ${innerRoundedClass} shadow-sm`}
        style={{
          backgroundColor: 'var(--accent)',
          transform: isTakeaway ? 'translateX(100%)' : 'translateX(0%)',
          transition: 'transform 280ms cubic-bezier(0.32, 0.72, 0, 1)',
        }}
      />
      <button
        type="button"
        onClick={() => onChange('dine_in')}
        className={`relative z-10 ${pyClass} ${innerRoundedClass} text-sm font-semibold transition-colors duration-200 cursor-pointer`}
        style={{
          color: !isTakeaway ? 'var(--accent-fg)' : 'var(--text-muted)',
        }}
      >
        В зале
      </button>
      <button
        type="button"
        onClick={() => onChange('takeaway')}
        className={`relative z-10 ${pyClass} ${innerRoundedClass} text-sm font-semibold transition-colors duration-200 cursor-pointer`}
        style={{
          color: isTakeaway ? 'var(--accent-fg)' : 'var(--text-muted)',
        }}
      >
        Навынос
      </button>
    </div>
  );
}
