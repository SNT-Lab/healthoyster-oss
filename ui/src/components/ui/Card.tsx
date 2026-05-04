export default function Card({
  children,
  className = '',
  hover = false,
  flat = false,
}: {
  children: React.ReactNode;
  className?: string;
  hover?: boolean;
  flat?: boolean;
}) {
  return (
    <div
      className={`rounded-xl ${flat ? 'bg-background-alt' : 'border border-border/60 bg-card'} p-6 ${
        hover ? 'transition-all hover:border-border hover:shadow-sm' : ''
      } ${className}`}
    >
      {children}
    </div>
  );
}
