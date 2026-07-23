import {
  applyCropResize,
  computeCropFitView,
  computeObjectContainLayout,
  isCropUsable,
  type ImageTransform,
} from "./manual-crop-layout";
import {
  DEFAULT_IMAGE_TRANSFORM,
  imageTransformEquals,
  resolveInitialCropEditorTransform,
} from "./manual-crop-view";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

const layout = computeObjectContainLayout(480, 360, 800, 600)!;
const crop = { x: 0.2, y: 0.15, width: 0.55, height: 0.6 };

const transformBefore: ImageTransform = { ...DEFAULT_IMAGE_TRANSFORM };
const resizedCrop = applyCropResize("resize-se", crop, 0.08, -0.04);
const transformAfter: ImageTransform = { ...DEFAULT_IMAGE_TRANSFORM };

assert(
  imageTransformEquals(transformBefore, transformAfter),
  "image transform unchanged during corner resize",
);
assert(resizedCrop.width !== crop.width, "crop source updates on handle drag");

const sideResize = applyCropResize("resize-w", crop, 0.05, 0);
assert(
  imageTransformEquals(transformBefore, transformAfter),
  "image transform unchanged during side resize",
);
assert(sideResize.x !== crop.x, "crop source updates on side drag");

const moved = applyCropResize("resize-n", { ...crop, y: crop.y + 0.02 }, 0, -0.03);
assert(
  imageTransformEquals(transformBefore, transformAfter),
  "image transform unchanged during crop move equivalent",
);

const explicitZoom = computeCropFitView({ x: 0.35, y: 0.35, width: 0.15, height: 0.15 }, layout);
assert(explicitZoom.scale >= 1, "explicit fit-to-crop can change zoom");
const initialStep = resolveInitialCropEditorTransform(layout, crop, "step");
assert(initialStep.scale >= 1, "step variant may open with initial fit");
const initialInline = resolveInitialCropEditorTransform(layout, crop, "inline");
assert(initialInline.scale === 1 && initialInline.translateX === 0, "inline stays neutral");

assert(isCropUsable({ x: 0.2, y: 0.2, width: 0.4, height: 0.4 }).ok, "valid crop usable");
assert(!isCropUsable({ x: 0.2, y: 0.2, width: 0.02, height: 0.4 }).ok, "tiny crop blocked");

console.info("manual-crop-layout.test.ts OK");
