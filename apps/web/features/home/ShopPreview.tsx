import { CtaLink } from "@/components/visuals/Cta";
import {
  EditorialMosaic,
  EditorialMosaicItem,
} from "@/components/ui/EditorialMosaic";
import { MediaCard } from "@/components/ui/MediaCard";
import { PageSection } from "@/components/ui/PageSection";
import { SectionHeader } from "@/components/ui/SectionHeader";
import { SHOP_PREVIEW_PRODUCTS } from "@/features/home/mock-data";
import { ProductMockVisual, type ProductVisualId } from "@/features/home/mock-visuals";

export function ShopPreview() {
  return (
    <PageSection tone="surface" id="shop-preview">
      <SectionHeader
        title="Dans la boutique"
        action={
          <CtaLink href="/shop" className="px-5 py-3 text-base">
            Voir la boutique
          </CtaLink>
        }
      />
      <EditorialMosaic>
        {SHOP_PREVIEW_PRODUCTS.map((product) => (
          <EditorialMosaicItem
            key={product.id}
            colSpan={product.colSpan as 1 | 2 | 3 | 4 | 5 | 6}
            rowSpan={product.rowSpan as 1 | 2 | 3}
          >
            <MediaCard
              href="/shop"
              title={product.name}
              meta={product.category}
              mediaKind="product"
              mediaMinHeight={product.mediaMinHeight}
              media={<ProductMockVisual id={product.id as ProductVisualId} />}
            />
          </EditorialMosaicItem>
        ))}
      </EditorialMosaic>
    </PageSection>
  );
}
