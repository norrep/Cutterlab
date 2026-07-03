export { HeroRenderer } from "@/features/rendering/hero-renderer/HeroRenderer";
export type { HeroRendererProps } from "@/features/rendering/hero-renderer/HeroRenderer";
export {
  HERO_ENVIRONMENT_CONFIG,
  HERO_ENVIRONMENT_SUPPLEMENTAL_LIGHTING,
  type HeroEnvironmentConfig,
  type HeroEnvironmentPreset,
} from "@/features/rendering/hero-renderer/environment/environment-config";
export { HeroEnvironment } from "@/features/rendering/hero-renderer/environment/HeroEnvironment";
export {
  HERO_CONTACT_SHADOW_CONFIG,
  type HeroContactShadowConfig,
  type HeroContactLayerConfig,
  type HeroDirectionalShadowConfig,
} from "@/features/rendering/hero-renderer/contact-shadow/contact-shadow-config";
export { HeroContactShadow } from "@/features/rendering/hero-renderer/contact-shadow/HeroContactShadow";
export { DirectionalSoftShadow } from "@/features/rendering/hero-renderer/contact-shadow/DirectionalSoftShadow";
export { ContactShadowLayer } from "@/features/rendering/hero-renderer/contact-shadow/ContactShadowLayer";
export {
  HERO_NORMAL_CONFIG,
  type HeroNormalConfig,
} from "@/features/rendering/hero-renderer/mesh/normal-config";
export { computeCreaseNormals } from "@/features/rendering/hero-renderer/mesh/compute-crease-normals";
export { HeroMeshNormals } from "@/features/rendering/hero-renderer/mesh/HeroMeshNormals";
export {
  HERO_COMPOSER_CONFIG,
  type HeroComposerConfig,
} from "@/features/rendering/hero-renderer/composer/composer-config";
export { HeroComposer } from "@/features/rendering/hero-renderer/composer/HeroComposer";
export {
  HERO_STUDIO_KEY,
  HERO_STUDIO_LIGHTING,
  heroShadowCatcherOffset,
  heroShadowLightPosition,
  heroSphericalLightPosition,
  type HeroStudioKeyConfig,
  type HeroStudioLightConfig,
  type HeroStudioAreaLightConfig,
} from "@/features/rendering/hero-renderer/lighting/studio-light-config";
export { HeroStudioLighting } from "@/features/rendering/hero-renderer/lighting/HeroStudioLighting";
export {
  MATERIAL_PROFILES,
  DEFAULT_MATERIAL_PROFILE_ID,
  getMaterialProfile,
  type MaterialProfile,
  type MaterialProfileId,
} from "@/features/rendering/hero-renderer/materials/material-profiles";
export {
  HERO_PLA_MATERIAL_CONFIG,
  type HeroPlaMaterialConfig,
} from "@/features/rendering/hero-renderer/materials/pla-material-config";
export { createHeroPlaMaterial } from "@/features/rendering/hero-renderer/materials/create-hero-pla-material";
export { MaterialProfileProvider, useMaterialProfile } from "@/features/rendering/hero-renderer/materials/material-profile-context";
export { useHeroMaterial } from "@/features/rendering/hero-renderer/materials/use-hero-material";
export {
  HERO_AO_CONFIG,
  type HeroAoConfig,
} from "@/features/rendering/hero-renderer/ao/ao-config";
export { applyHeroAoConfig } from "@/features/rendering/hero-renderer/ao/apply-hero-ao-config";
export { HeroN8AOPass } from "@/features/rendering/hero-renderer/ao/hero-n8ao-pass";
export {
  useHeroQualityTier,
  isHeroAoEnabledForTier,
  isHeroFxaaEnabledForTier,
  type HeroQualityTier,
} from "@/features/rendering/hero-renderer/quality/use-hero-quality-tier";
export { getHeroViewportDpr } from "@/features/rendering/hero-renderer/quality/hero-viewport-dpr";
