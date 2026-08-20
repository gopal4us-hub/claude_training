// Minimal hand-rolled icon set (no icon library dependency). Every icon is
// paired with a visible text label wherever it is used -- CLAUDE.md section
// 12 requires status to never be conveyed by color alone.

export type IconProps = { className?: string };

const base = "h-4 w-4 shrink-0";

export function CheckCircleIcon({ className = "" }: IconProps) {
  return (
    <svg viewBox="0 0 20 20" fill="currentColor" aria-hidden="true" className={`${base} ${className}`}>
      <path
        fillRule="evenodd"
        d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.53-9.28a.75.75 0 10-1.06-1.06L9 11.19l-1.47-1.47a.75.75 0 10-1.06 1.06l2 2a.75.75 0 001.06 0l4-4z"
        clipRule="evenodd"
      />
    </svg>
  );
}

export function ExclamationTriangleIcon({ className = "" }: IconProps) {
  return (
    <svg viewBox="0 0 20 20" fill="currentColor" aria-hidden="true" className={`${base} ${className}`}>
      <path
        fillRule="evenodd"
        d="M9.4 2.72a.75.75 0 011.2 0l7.5 13.5A.75.75 0 0117.5 17.5h-15a.75.75 0 01-.6-1.28l7.5-13.5zM10 7a.75.75 0 01.75.75v3.5a.75.75 0 01-1.5 0v-3.5A.75.75 0 0110 7zm0 7a.9.9 0 100 1.8.9.9 0 000-1.8z"
        clipRule="evenodd"
      />
    </svg>
  );
}

export function XCircleIcon({ className = "" }: IconProps) {
  return (
    <svg viewBox="0 0 20 20" fill="currentColor" aria-hidden="true" className={`${base} ${className}`}>
      <path
        fillRule="evenodd"
        d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.28 7.22a.75.75 0 10-1.06 1.06L8.94 10l-1.72 1.72a.75.75 0 101.06 1.06L10 11.06l1.72 1.72a.75.75 0 101.06-1.06L11.06 10l1.72-1.72a.75.75 0 10-1.06-1.06L10 8.94 8.28 7.22z"
        clipRule="evenodd"
      />
    </svg>
  );
}

export function MinusCircleIcon({ className = "" }: IconProps) {
  return (
    <svg viewBox="0 0 20 20" fill="currentColor" aria-hidden="true" className={`${base} ${className}`}>
      <path
        fillRule="evenodd"
        d="M10 18a8 8 0 100-16 8 8 0 000 16zM6.75 9.25a.75.75 0 000 1.5h6.5a.75.75 0 000-1.5h-6.5z"
        clipRule="evenodd"
      />
    </svg>
  );
}

export function ClockIcon({ className = "" }: IconProps) {
  return (
    <svg viewBox="0 0 20 20" fill="currentColor" aria-hidden="true" className={`${base} ${className}`}>
      <path
        fillRule="evenodd"
        d="M10 18a8 8 0 100-16 8 8 0 000 16zm.75-13a.75.75 0 00-1.5 0v5c0 .2.08.39.22.53l3 3a.75.75 0 101.06-1.06l-2.78-2.78V5z"
        clipRule="evenodd"
      />
    </svg>
  );
}

export function ArrowPathIcon({ className = "" }: IconProps) {
  return (
    <svg viewBox="0 0 20 20" fill="currentColor" aria-hidden="true" className={`${base} ${className}`}>
      <path
        fillRule="evenodd"
        d="M15.312 5.312a5.5 5.5 0 00-9.201 2.466.75.75 0 11-1.454-.366A7 7 0 0116.5 4.393V3.75a.75.75 0 011.5 0v3a.75.75 0 01-.75.75h-3a.75.75 0 010-1.5h1.06zM4.688 14.688a5.5 5.5 0 009.201-2.466.75.75 0 111.454.366A7 7 0 013.5 15.607v.643a.75.75 0 01-1.5 0v-3A.75.75 0 012.75 12.5h3a.75.75 0 010 1.5H4.688z"
        clipRule="evenodd"
      />
    </svg>
  );
}

export function MagnifyingGlassIcon({ className = "" }: IconProps) {
  return (
    <svg viewBox="0 0 20 20" fill="currentColor" aria-hidden="true" className={`${base} ${className}`}>
      <path
        fillRule="evenodd"
        d="M9 3.5a5.5 5.5 0 100 11 5.5 5.5 0 000-11zM2 9a7 7 0 1112.452 4.391l3.328 3.329a.75.75 0 11-1.06 1.06l-3.329-3.328A7 7 0 012 9z"
        clipRule="evenodd"
      />
    </svg>
  );
}

export function ArrowUpIcon({ className = "" }: IconProps) {
  return (
    <svg viewBox="0 0 20 20" fill="currentColor" aria-hidden="true" className={`${base} ${className}`}>
      <path
        fillRule="evenodd"
        d="M10 17a.75.75 0 01-.75-.75V5.612L5.03 9.83a.75.75 0 01-1.06-1.06l5.5-5.5a.75.75 0 011.06 0l5.5 5.5a.75.75 0 01-1.06 1.06l-4.22-4.218V16.25A.75.75 0 0110 17z"
        clipRule="evenodd"
      />
    </svg>
  );
}

export function ArrowDownIcon({ className = "" }: IconProps) {
  return (
    <svg viewBox="0 0 20 20" fill="currentColor" aria-hidden="true" className={`${base} ${className}`}>
      <path
        fillRule="evenodd"
        d="M10 3a.75.75 0 01.75.75v10.638l4.22-4.218a.75.75 0 111.06 1.06l-5.5 5.5a.75.75 0 01-1.06 0l-5.5-5.5a.75.75 0 111.06-1.06l4.22 4.218V3.75A.75.75 0 0110 3z"
        clipRule="evenodd"
      />
    </svg>
  );
}

export function InformationCircleIcon({ className = "" }: IconProps) {
  return (
    <svg viewBox="0 0 20 20" fill="currentColor" aria-hidden="true" className={`${base} ${className}`}>
      <path
        fillRule="evenodd"
        d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z"
        clipRule="evenodd"
      />
    </svg>
  );
}
