"use client";

import { ContactShadowLayer } from "@/features/rendering/hero-renderer/contact-shadow/ContactShadowLayer";
import { DirectionalSoftShadow } from "@/features/rendering/hero-renderer/contact-shadow/DirectionalSoftShadow";
import type { HeroContactShadowConfig } from "@/features/rendering/hero-renderer/contact-shadow/contact-shadow-config";

interface HeroContactShadowProps {
  config: HeroContactShadowConfig;
  modelReady: boolean;
}

/**
 * Ombre studio produit — contact (ancrage) + directionnelle douce (softbox key arrière-droite).
 */
export function HeroContactShadow({ config, modelReady }: HeroContactShadowProps) {
  if (!config.enabled || !modelReady) return null;

  return (
    <>
      <DirectionalSoftShadow config={config.directional} modelReady={modelReady} />
      <ContactShadowLayer
        config={config.contact}
        frames={config.frames}
        modelReady={modelReady}
      />
    </>
  );
}
