import { Color } from "three";
import type { N8AOPass } from "n8ao";
import type { HeroAoConfig } from "@/features/rendering/hero-renderer/ao/ao-config";

/** Applique le preset AO — une seule fois à la création du pass. */
export function applyHeroAoConfig(pass: N8AOPass, config: HeroAoConfig): void {
  pass.configuration.aoRadius = config.aoRadius;
  pass.configuration.distanceFalloff = config.distanceFalloff;
  pass.configuration.intensity = config.intensity;
  pass.configuration.color = new Color(config.color);
  pass.configuration.halfRes = config.halfRes;
  pass.configuration.depthAwareUpsampling = true;
  pass.configuration.gammaCorrection = false;
  pass.configuration.transparencyAware = true;
  pass.setQualityMode(config.qualityMode);
}
