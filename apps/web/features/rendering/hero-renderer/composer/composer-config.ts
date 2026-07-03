/**
 * Configuration post-processing — Hero Product Renderer étape 4.
 * AgX via OutputPass. FXAA desktop — ~1 ms, corrige l'aliasing du composer.
 */

export interface HeroComposerFxaaConfig {
  enabled: boolean;
  /** Désactivé sur tier mobile (auto). */
  autoTier: boolean;
}

export interface HeroComposerConfig {
  enabled: boolean;
  /** Exposition AgX — lift produit blanc sans toucher au matériau. */
  exposure: number;
  fxaa: HeroComposerFxaaConfig;
}

export const HERO_COMPOSER_CONFIG: HeroComposerConfig = {
  enabled: true,
  exposure: 1.38,
  fxaa: {
    enabled: true,
    autoTier: true,
  },
};
