import Image from "next/image";
import Link from "next/link";
import type { ReactNode } from "react";
import { Badge } from "@/components/ui/Badge";
import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";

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
      className={cn(
        "relative flex-1 overflow-hidden rounded-t-card bg-background",
        mediaMinHeight,
      )}
    >
      {comingSoon ? (
        <span className="absolute left-4 top-4 z-10">
          <Badge>Bientôt</Badge>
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
      <div className={cn("flex shrink-0 flex-col gap-1.5", ds.card.padding)}>
        {meta ? <p className={ds.text.overline}>{meta}</p> : null}
        <h3 className={cn(ds.text.cardTitle, "md:text-lg")}>{title}</h3>
        {subtitle ? <p className={ds.text.body}>{subtitle}</p> : null}
        {footer ? <div className="mt-3">{footer}</div> : null}
      </div>
    </>
  );

  const cardClass = cn(
    "group flex h-full min-h-0 w-full flex-col overflow-hidden",
    ds.card.base,
    ds.transition,
    isInactive
      ? "cursor-default border-dashed border-border/80 bg-background/80 hover:border-border/80 hover:shadow-card"
      : cn("border-border", ds.card.interactive),
    className,
  );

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
