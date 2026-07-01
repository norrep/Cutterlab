import Image from "next/image";
import Link from "next/link";
import type { ReactNode } from "react";

export type MediaCardMediaKind = "image" | "drawing" | "contour" | "preview3d" | "product";

interface MediaCardProps {
  title: string;
  subtitle?: string;
  meta?: string;
  href?: string;
  imageSrc?: string;
  imageAlt?: string;
  mediaKind?: MediaCardMediaKind;
  media?: ReactNode;
  mediaMinHeight?: string;
  footer?: ReactNode;
  /** Elegant disabled state for upcoming items */
  comingSoon?: boolean;
  dimmed?: boolean;
  className?: string;
}

export function MediaCard({
  title,
  subtitle,
  meta,
  href,
  imageSrc,
  imageAlt,
  mediaKind = "image",
  media,
  mediaMinHeight = "min-h-[140px]",
  footer,
  comingSoon = false,
  dimmed = false,
  className = "",
}: MediaCardProps) {
  const isInactive = comingSoon || dimmed;

  const mediaBlock = (
    <div
      data-media-kind={mediaKind}
      className={`relative flex-1 overflow-hidden rounded-t-card bg-background ${mediaMinHeight}`}
    >
      {comingSoon ? (
        <span className="absolute left-4 top-4 z-10 rounded-full border border-foreground/15 bg-surface/95 px-3 py-1 text-[11px] font-semibold uppercase tracking-wider text-foreground/80 backdrop-blur-sm">
          Bientôt
        </span>
      ) : null}
      {imageSrc ? (
        <Image
          src={imageSrc}
          alt={imageAlt ?? title}
          fill
          className="object-cover"
          sizes="(max-width: 768px) 100vw, 33vw"
        />
      ) : media ? (
        <div className="h-full min-h-[inherit] w-full overflow-hidden">{media}</div>
      ) : (
        <div
          data-media-placeholder
          className="flex h-full min-h-[inherit] items-center justify-center"
          aria-hidden
        >
          <span className="text-4xl text-muted/40">◻</span>
        </div>
      )}
      {comingSoon ? (
        <div
          className="pointer-events-none absolute inset-0 bg-background/40 backdrop-blur-[1px]"
          aria-hidden
        />
      ) : null}
    </div>
  );

  const body = (
    <>
      {mediaBlock}
      <div className="flex shrink-0 flex-col gap-1.5 p-5 md:p-6">
        {meta ? (
          <p className="text-[11px] font-semibold uppercase tracking-wider text-muted">{meta}</p>
        ) : null}
        <h3 className="text-base font-semibold leading-snug text-foreground md:text-lg">
          {title}
        </h3>
        {subtitle ? (
          <p className="text-sm leading-relaxed text-foreground/65">{subtitle}</p>
        ) : null}
        {footer ? <div className="mt-3">{footer}</div> : null}
      </div>
    </>
  );

  const cardClass = `group flex h-full min-h-0 w-full flex-col overflow-hidden rounded-card border bg-surface shadow-card transition-all ${
    isInactive
      ? "cursor-default border-dashed border-border/80 bg-background/80 hover:border-border/80 hover:shadow-card"
      : "border-border hover:border-accent-lime/35 hover:shadow-elevated"
  } ${className}`;

  if (href && !comingSoon) {
    return (
      <Link href={href} data-component="media-card" className={cardClass}>
        {body}
      </Link>
    );
  }

  return (
    <article
      data-component="media-card"
      data-coming-soon={comingSoon ? "true" : undefined}
      className={cardClass}
      aria-disabled={comingSoon ? true : undefined}
    >
      {body}
    </article>
  );
}
