interface RangeFieldProps {
  id: string;
  label?: string;
  hint?: string;
  value: number;
  min: number;
  max: number;
  step?: number;
  unit?: string;
  hideValue?: boolean;
  onChange: (value: number) => void;
  onAdjustStart?: () => void;
  onAdjust?: () => void;
  onAdjustEnd?: () => void;
  onValueFocusStart?: () => void;
  onValueFocusEnd?: () => void;
}

export function RangeField({
  id,
  label,
  hint,
  value,
  min,
  max,
  step = 1,
  unit,
  hideValue = false,
  onChange,
  onAdjustStart,
  onAdjust,
  onAdjustEnd,
  onValueFocusStart,
  onValueFocusEnd,
}: RangeFieldProps) {
  const display = unit ? `${value} ${unit}` : String(value);

  return (
    <div data-component="range-field" className="space-y-2">
      {!hideValue || label ? (
        <div className="flex items-baseline justify-between gap-3">
          {label ? (
            <label htmlFor={id} className="text-sm font-medium text-foreground">
              {label}
            </label>
          ) : (
            <span className="sr-only">{id}</span>
          )}
          {!hideValue ? (
            <span
              className="ml-auto text-sm font-semibold tabular-nums text-foreground/80"
              onMouseEnter={onValueFocusStart}
              onMouseLeave={onValueFocusEnd}
              onTouchStart={onValueFocusStart}
              onTouchEnd={onValueFocusEnd}
              onTouchCancel={onValueFocusEnd}
            >
              {display}
            </span>
          ) : null}
        </div>
      ) : (
        <span className="sr-only">{id}</span>
      )}
      {hint ? (
        <p className="text-xs leading-relaxed text-foreground/55">{hint}</p>
      ) : null}
      <input
        id={id}
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onPointerDown={() => onAdjustStart?.()}
        onPointerUp={() => onAdjustEnd?.()}
        onPointerCancel={() => onAdjustEnd?.()}
        onChange={(e) => {
          onAdjust?.();
          onChange(Number(e.target.value));
        }}
        className="h-2 w-full cursor-pointer appearance-none rounded-full bg-border accent-accent-lime"
      />
    </div>
  );
}

interface ToggleFieldProps {
  id: string;
  label: string;
  hint?: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
}

export function ToggleField({ id, label, hint, checked, onChange }: ToggleFieldProps) {
  return (
    <div data-component="toggle-field" className="flex items-start justify-between gap-4">
      <div className="space-y-1">
        <label htmlFor={id} className="text-sm font-medium text-foreground">
          {label}
        </label>
        {hint ? (
          <p className="text-xs leading-relaxed text-foreground/55">{hint}</p>
        ) : null}
      </div>
      <button
        id={id}
        type="button"
        role="switch"
        aria-checked={checked}
        onClick={() => onChange(!checked)}
        className={`relative h-7 w-12 shrink-0 rounded-full border transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-lime ${
          checked
            ? "border-accent-lime bg-accent-lime"
            : "border-border bg-surface"
        }`}
      >
        <span
          aria-hidden
          className={`absolute top-0.5 h-5 w-5 rounded-full bg-surface shadow-card transition-transform ${
            checked ? "translate-x-6" : "translate-x-1"
          }`}
        />
      </button>
    </div>
  );
}
