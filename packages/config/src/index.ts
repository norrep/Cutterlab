/**
 * Front-facing config stubs — Sprint 1.
 * Business limits remain in Python config.py until API Sprint 6.
 */

export const APP_NAME = "Cutterlab";
export const APP_TAGLINE = "Vos dessins. Nos outils.";

export const ROUTES = {
  home: "/",
  workshop: "/workshop",
  gallery: "/gallery",
  shop: "/shop",
} as const;

export const WORKSHOP_SIZE_CM = {
  min: 6,
  max: 15,
  default: 8,
} as const;
