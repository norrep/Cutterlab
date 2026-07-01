export function BrandSignature({ className = "" }: { className?: string }) {
  return (
    <span
      className={`text-[10px] font-medium uppercase tracking-[0.12em] text-foreground/55 ${className}`}
    >
      Custom made by Cutterlab
    </span>
  );
}
