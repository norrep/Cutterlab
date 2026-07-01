import { CtaLink } from "@/components/visuals/Cta";
import {
  EditorialMosaic,
  EditorialMosaicItem,
} from "@/components/ui/EditorialMosaic";
import { MediaCard } from "@/components/ui/MediaCard";
import { PageSection } from "@/components/ui/PageSection";
import { SectionHeader } from "@/components/ui/SectionHeader";
import { TOOL_CARDS } from "@/features/home/mock-data";
import { ToolMockVisual, type ToolVisualId } from "@/features/home/mock-visuals";

export function ToolCardsSection() {
  return (
    <PageSection id="tools">
      <SectionHeader
        title={
          <>
            Des outils.
            <br />
            Plusieurs possibilités.
          </>
        }
      />
      <EditorialMosaic>
        {TOOL_CARDS.map((tool) => (
          <EditorialMosaicItem
            key={tool.id}
            colSpan={tool.colSpan as 1 | 2 | 3 | 4 | 5 | 6}
            rowSpan={tool.rowSpan as 1 | 2 | 3}
          >
            <MediaCard
              title={tool.label}
              subtitle={tool.description}
              mediaKind="product"
              mediaMinHeight={tool.mediaMinHeight}
              media={<ToolMockVisual id={tool.id as ToolVisualId} />}
              comingSoon={!tool.available}
              footer={
                tool.available ? (
                  <CtaLink href="/workshop">Créer mon outil</CtaLink>
                ) : undefined
              }
            />
          </EditorialMosaicItem>
        ))}
      </EditorialMosaic>
    </PageSection>
  );
}
