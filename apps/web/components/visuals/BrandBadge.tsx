interface BrandBadgeProps {
  className?: string;
  size?: "sm" | "md";
}

export function BrandBadge({ className = "", size = "sm" }: BrandBadgeProps) {
  const dim = size === "sm" ? 28 : 36;

  return (
    <svg
      width={dim}
      height={dim * 0.72}
      viewBox="0 0 36 26"
      className={className}
      aria-label="Cutterlab"
      role="img"
    >
      <rect
        x="1"
        y="1"
        width="34"
        height="24"
        rx="4"
        fill="#1A1A1A"
        opacity="0.92"
      />
      <rect x="4" y="4" width="28" height="18" rx="2" fill="#C5EF00" opacity="0.95" />
      <text
        x="18"
        y="16"
        textAnchor="middle"
        fill="#1A1A1A"
        fontSize="7"
        fontWeight="700"
        fontFamily="system-ui, sans-serif"
      >
        CL
      </text>
    </svg>
  );
}
