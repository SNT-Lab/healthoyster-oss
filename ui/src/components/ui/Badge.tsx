type Variant =
  | 'default'
  | 'healthy'
  | 'degraded'
  | 'error'
  | 'pending'
  | 'running'
  | 'completed'
  | 'failed'
  | 'high'
  | 'medium'
  | 'low'
  | 'critical'
  | 'compliant'
  | 'violation';

const styles: Record<Variant, string> = {
  default: 'bg-stone-100 text-stone-600 dark:bg-stone-800 dark:text-stone-400',
  healthy: 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/40 dark:text-emerald-400',
  degraded: 'bg-amber-50 text-amber-700 dark:bg-amber-950/40 dark:text-amber-400',
  error: 'bg-red-50 text-red-700 dark:bg-red-950/40 dark:text-red-400',
  pending: 'bg-stone-100 text-stone-600 dark:bg-stone-800 dark:text-stone-400',
  running: 'bg-sky-50 text-sky-700 dark:bg-sky-950/40 dark:text-sky-400',
  completed: 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/40 dark:text-emerald-400',
  failed: 'bg-red-50 text-red-700 dark:bg-red-950/40 dark:text-red-400',
  high: 'bg-orange-50 text-orange-700 dark:bg-orange-950/40 dark:text-orange-400',
  medium: 'bg-amber-50 text-amber-700 dark:bg-amber-950/40 dark:text-amber-400',
  low: 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/40 dark:text-emerald-400',
  critical: 'bg-red-50 text-red-700 dark:bg-red-950/40 dark:text-red-400',
  compliant: 'bg-teal-50 text-teal-700 dark:bg-teal-950/40 dark:text-teal-400',
  violation: 'bg-red-50 text-red-700 dark:bg-red-950/40 dark:text-red-400',
};

export default function Badge({ variant = 'default', children }: { variant?: Variant; children: React.ReactNode }) {
  return (
    <span className={`inline-flex items-center rounded-full px-2 py-0.5 text-[10px] font-medium ${styles[variant] || styles.default}`}>
      {children}
    </span>
  );
}
