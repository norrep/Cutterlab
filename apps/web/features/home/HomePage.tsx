import { GalleryTeaser } from "@/features/home/GalleryTeaser";
import { HomeHero } from "@/features/home/HomeHero";
import { ShopPreview } from "@/features/home/ShopPreview";
import { ToolCardsSection } from "@/features/home/ToolCardsSection";

export function HomePage() {
  return (
    <>
      <HomeHero />
      <GalleryTeaser />
      <ToolCardsSection />
      <ShopPreview />
    </>
  );
}
