import type { ReactNode } from "react";

interface EditorialMosaicProps {
  children: ReactNode;
  /** Taller rows for hero cards; secondary rows stay compact */
  className?: string;
}

/**
 * 6-column editorial mosaic — dense packing, equal row rhythm.
 * Compose with: 1 hero (3×2) + 2 stacked secondary (3×1 each) + 3 equal footers (2×1).
 */
export function EditorialMosaic({ children, className = "" }: EditorialMosaicProps) {
  return (
    <div
      data-component="editorial-mosaic"
      className={`grid grid-flow-dense grid-cols-2 gap-4 md:auto-rows-[minmax(10.5rem,auto)] md:grid-cols-6 md:gap-5 ${className}`}
    >
      {children}
    </div>
  );
}

type Span = 1 | 2 | 3 | 4 | 5 | 6;

interface EditorialMosaicItemProps {
  children: ReactNode;
  colSpan?: Span;
  rowSpan?: 1 | 2 | 3;
  className?: string;
}

const colSpanClasses: Record<Span, string> = {
  1: "col-span-1 md:col-span-1",
  2: "col-span-1 md:col-span-2",
  3: "col-span-2 md:col-span-3",
  4: "col-span-2 md:col-span-4",
  5: "col-span-2 md:col-span-5",
  6: "col-span-2 md:col-span-6",
};

const rowSpanClasses: Record<1 | 2 | 3, string> = {
  1: "row-span-1",
  2: "row-span-1 md:row-span-2",
  3: "row-span-1 md:row-span-3",
};

export function EditorialMosaicItem({
  children,
  colSpan = 2,
  rowSpan = 1,
  className = "",
}: EditorialMosaicItemProps) {
  return (
    <div
      data-component="editorial-mosaic-item"
      data-col-span={colSpan}
      data-row-span={rowSpan}
      className={`flex min-h-0 ${colSpanClasses[colSpan]} ${rowSpanClasses[rowSpan]} ${className}`}
    >
      <div className="flex min-h-0 w-full flex-1">{children}</div>
    </div>
  );
}
