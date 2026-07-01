import {
  EditorialMosaic,
  EditorialMosaicItem,
} from "@/components/ui/EditorialMosaic";
import { MediaCard } from "@/components/ui/MediaCard";
import { PageSection } from "@/components/ui/PageSection";
import { SectionHeader } from "@/components/ui/SectionHeader";
import { GALLERY_TEASER_ITEMS } from "@/features/home/mock-data";
import { GalleryMockVisual, type GalleryVisualId } from "@/features/home/mock-visuals";

export function GalleryTeaser() {
  return (
    <PageSection tone="surface" id="gallery-teaser">
      <SectionHeader
        title={
          <>
            Pour les céramistes.
            <br />
            Adopté bien au-delà.
          </>
        }
      />
      <EditorialMosaic>
        {GALLERY_TEASER_ITEMS.map((item) => (
          <EditorialMosaicItem
            key={item.id}
            colSpan={item.colSpan as 1 | 2 | 3 | 4 | 5 | 6}
            rowSpan={item.rowSpan as 1 | 2 | 3}
          >
            <MediaCard
              href="/gallery"
              title={item.label}
              subtitle={item.subtitle}
              mediaKind="image"
              mediaMinHeight={item.mediaMinHeight}
              media={<GalleryMockVisual id={item.id as GalleryVisualId} />}
            />
          </EditorialMosaicItem>
        ))}
      </EditorialMosaic>
    </PageSection>
  );
}
