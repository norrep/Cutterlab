"use client";



import { useCallback, useEffect, useRef, useState } from "react";

import { cn } from "@/lib/cn";

import { ds } from "@/lib/ds";

import type { WorkshopManualCropBox } from "@/features/workshop/import-workshop-drawing";

import { DEFAULT_MANUAL_CROP } from "@/features/workshop/import-workshop-drawing";
import { FULL_IMAGE_CROP } from "@/features/workshop/raster-crop-state";

import {
  applyCropResize,
  clampImageCrop,
  computeObjectContainLayout,
  isCropUsable,
  imageCropToOverlayPixels,
  type CropResizeMode,
  type ImageTransform,
  type ObjectContainLayout,
} from "@/features/workshop/manual-crop-layout";
import {
  DEFAULT_IMAGE_TRANSFORM,
  resolveInitialCropEditorTransform,
} from "@/features/workshop/manual-crop-view";



interface ManualCropEditorProps {
  imageUrl: string;
  initialCrop: WorkshopManualCropBox;
  onApply: (crop: WorkshopManualCropBox) => void;

  onCancel?: () => void;

  applying?: boolean;

  /** Plein écran centré — étape recadrage obligatoire. */

  variant?: "inline" | "step";

  /** Titre personnalisé pour le parcours Smart Import. */

  stepTitle?: string;

  stepSubtitle?: string;

}



type DragMode = "move" | CropResizeMode | "pan" | null;



const MIN_ZOOM = 1;

const MAX_ZOOM = 4;

const ZOOM_STEP = 0.12;

const HANDLE_CLASS =

  "absolute z-10 border-2 border-accent-lime bg-surface shadow-sm touch-none";



function applyResize(
  mode: CropResizeMode,
  start: WorkshopManualCropBox,
  ndx: number,
  ndy: number,
): WorkshopManualCropBox {
  return applyCropResize(mode, start, ndx, ndy);
}



function CropHandle({

  className,

  cursor,

  label,

  onPointerDown,

}: {

  className: string;

  cursor: string;

  label: string;

  onPointerDown: (event: React.PointerEvent) => void;

}) {

  return (

    <div

      role="button"

      tabIndex={-1}

      aria-label={label}

      className={cn(HANDLE_CLASS, className)}

      style={{ cursor }}

      onPointerDown={(event) => {

        event.stopPropagation();

        onPointerDown(event);

      }}

    />

  );

}



export function ManualCropEditor({
  imageUrl,
  initialCrop,
  onApply,

  onCancel,

  applying = false,

  variant = "inline",

  stepTitle = "Vérifiez le dessin détecté",

  stepSubtitle = "",

}: ManualCropEditorProps) {

  const isStep = variant === "step";

  const [crop, setCrop] = useState<WorkshopManualCropBox>(

    clampImageCrop(initialCrop ?? DEFAULT_MANUAL_CROP),

  );

  const cropUsability = isCropUsable(crop);

  const [layout, setLayout] = useState<ObjectContainLayout | null>(null);

  const [imageTransform, setImageTransform] = useState<ImageTransform>(DEFAULT_IMAGE_TRANSFORM);

  const viewInitializedRef = useRef(false);

  const lastImageUrlRef = useRef(imageUrl);



  const containerRef = useRef<HTMLDivElement>(null);

  const imageSizeRef = useRef({ width: 0, height: 0 });

  const dragRef = useRef<{

    mode: DragMode;

    startX: number;

    startY: number;

    startCrop: WorkshopManualCropBox;

    startPan: ImageTransform;

  } | null>(null);



  const syncLayout = useCallback(() => {

    const container = containerRef.current;

    const { width: imageWidth, height: imageHeight } = imageSizeRef.current;

    if (!container || imageWidth <= 0 || imageHeight <= 0) return;



    const rect = container.getBoundingClientRect();

    setLayout(

      computeObjectContainLayout(rect.width, rect.height, imageWidth, imageHeight),

    );

  }, []);



  useEffect(() => {
    if (lastImageUrlRef.current !== imageUrl) {
      lastImageUrlRef.current = imageUrl;
      viewInitializedRef.current = false;
      setImageTransform(DEFAULT_IMAGE_TRANSFORM);
    }
    setCrop(clampImageCrop(initialCrop ?? DEFAULT_MANUAL_CROP));
  }, [imageUrl, initialCrop]);



  useEffect(() => {

    const container = containerRef.current;

    if (!container) return;



    syncLayout();

    const observer = new ResizeObserver(() => syncLayout());

    observer.observe(container);

    return () => observer.disconnect();

  }, [syncLayout]);

  useEffect(() => {
    if (variant !== "step" || !layout || viewInitializedRef.current) return;
    viewInitializedRef.current = true;
    setImageTransform(
      resolveInitialCropEditorTransform(layout, clampImageCrop(initialCrop), variant),
    );
  }, [layout, variant, initialCrop]);

  const handleImageLoad = useCallback(

    (event: React.SyntheticEvent<HTMLImageElement>) => {

      const img = event.currentTarget;

      imageSizeRef.current = {

        width: img.naturalWidth,

        height: img.naturalHeight,

      };

      syncLayout();

    },

    [syncLayout],

  );



  const beginDrag = useCallback(

    (mode: DragMode, event: React.PointerEvent) => {

      if (applying || !layout) return;

      event.preventDefault();

      event.currentTarget.setPointerCapture(event.pointerId);

      dragRef.current = {

        mode,

        startX: event.clientX,

        startY: event.clientY,

        startCrop: crop,

        startPan: { ...imageTransform },

      };

    },

    [applying, crop, layout, imageTransform],

  );



  const onPointerMove = useCallback(

    (event: React.PointerEvent) => {

      const drag = dragRef.current;

      if (!drag || !layout) return;



      const dx = event.clientX - drag.startX;

      const dy = event.clientY - drag.startY;



      if (drag.mode === "pan") {

        setImageTransform({

          ...drag.startPan,

          translateX: drag.startPan.translateX + dx,

          translateY: drag.startPan.translateY + dy,

        });

        return;

      }



      const scaleX = layout.displayWidth * imageTransform.scale;

      const scaleY = layout.displayHeight * imageTransform.scale;

      const ndx = dx / scaleX;

      const ndy = dy / scaleY;

      const start = drag.startCrop;



      if (drag.mode === "move") {

        setCrop(

          clampImageCrop({

            ...start,

            x: start.x + ndx,

            y: start.y + ndy,

          }),

        );

        return;

      }



      if (drag.mode && drag.mode.startsWith("resize-")) {

        setCrop(applyResize(drag.mode, start, ndx, ndy));

      }

    },

    [layout, imageTransform],

  );



  const endDrag = useCallback((event: React.PointerEvent) => {

    if (dragRef.current) {

      event.currentTarget.releasePointerCapture(event.pointerId);

      dragRef.current = null;

    }

  }, []);



  const handleWheel = useCallback((event: React.WheelEvent) => {

    event.preventDefault();

    setImageTransform((prev) => {

      const delta = event.deltaY > 0 ? -ZOOM_STEP : ZOOM_STEP;

      return {

        ...prev,

        scale: Math.min(MAX_ZOOM, Math.max(MIN_ZOOM, prev.scale + delta)),

      };

    });

  }, []);



  const resetCrop = useCallback(() => {
    setCrop(clampImageCrop(initialCrop ?? DEFAULT_MANUAL_CROP));
  }, [initialCrop]);

  const useFullImage = useCallback(() => {
    setCrop(clampImageCrop(FULL_IMAGE_CROP));
  }, []);



  const overlay = layout ? imageCropToOverlayPixels(crop, layout) : null;



  const stageTransform = layout

    ? {

        transform: `translate(${imageTransform.translateX}px, ${imageTransform.translateY}px) scale(${imageTransform.scale})`,

        transformOrigin: `${layout.offsetX + layout.displayWidth / 2}px ${layout.offsetY + layout.displayHeight / 2}px`,

      }

    : undefined;



  const dimRegions =

    overlay && layout

      ? {

          top: overlay.top,

          left: overlay.left,

          width: overlay.width,

          height: overlay.height,

          containerW: layout.containerWidth,

          containerH: layout.containerHeight,

        }

      : null;



  const beginResize = (mode: Exclude<DragMode, "move" | "pan" | null>) =>

    (event: React.PointerEvent) => beginDrag(mode, event);



  return (

    <div

      className={cn("flex flex-col", isStep ? "gap-5" : "space-y-3")}

      data-component="manual-crop-editor"

      data-variant={variant}

    >

      {!isStep ? (

        <p className="text-xs leading-relaxed text-foreground/55">

          Ajustez le cadre autour de votre dessin, puis validez.

        </p>

      ) : (

        <div className="space-y-1 text-center">

          <h2 className="text-lg font-semibold text-foreground">{stepTitle}</h2>

          {stepSubtitle ? (
            <p className="text-sm text-foreground/55">{stepSubtitle}</p>
          ) : null}

        </div>

      )}



      <div

        ref={containerRef}

        className={cn(

          "relative mx-auto w-full overflow-hidden rounded-card border border-border bg-[#1a1a1a]",

          isStep ? "min-h-[min(62vh,520px)] max-w-3xl" : "aspect-[4/3] max-w-sm",

        )}

        onPointerMove={onPointerMove}

        onPointerUp={endDrag}

        onPointerCancel={endDrag}

        onWheel={handleWheel}

      >

        <div className="absolute inset-0" style={stageTransform}>

          {/* eslint-disable-next-line @next/next/no-img-element */}

          <img

            src={imageUrl}

            alt="Source pour recadrage"

            className="h-full w-full object-contain"

            onLoad={handleImageLoad}

            draggable={false}

          />



          {dimRegions ? (

            <>

              <div

                className="absolute left-0 top-0 bg-black/55"

                style={{ width: "100%", height: dimRegions.top }}

                onPointerDown={(event) => beginDrag("pan", event)}

              />

              <div

                className="absolute left-0 bg-black/55"

                style={{

                  top: dimRegions.top,

                  width: dimRegions.left,

                  height: dimRegions.height,

                }}

                onPointerDown={(event) => beginDrag("pan", event)}

              />

              <div

                className="absolute bg-black/55"

                style={{

                  top: dimRegions.top,

                  left: dimRegions.left + dimRegions.width,

                  width: dimRegions.containerW - dimRegions.left - dimRegions.width,

                  height: dimRegions.height,

                }}

                onPointerDown={(event) => beginDrag("pan", event)}

              />

              <div

                className="absolute left-0 bg-black/55"

                style={{

                  top: dimRegions.top + dimRegions.height,

                  width: "100%",

                  height: dimRegions.containerH - dimRegions.top - dimRegions.height,

                }}

                onPointerDown={(event) => beginDrag("pan", event)}

              />



              <div

                className="absolute border-2 border-accent-lime shadow-[0_0_0_1px_rgba(0,0,0,0.35)_inset]"

                style={{

                  left: `${overlay!.left}px`,

                  top: `${overlay!.top}px`,

                  width: `${overlay!.width}px`,

                  height: `${overlay!.height}px`,

                }}

              >

                <div

                  className="absolute inset-0 cursor-move"

                  onPointerDown={(event) => beginDrag("move", event)}

                />



                <CropHandle

                  className="-left-2 -top-2 h-4 w-4 rounded-full"

                  cursor="nwse-resize"

                  label="Coin haut-gauche"

                  onPointerDown={beginResize("resize-nw")}

                />

                <CropHandle

                  className="-right-2 -top-2 h-4 w-4 rounded-full"

                  cursor="nesw-resize"

                  label="Coin haut-droit"

                  onPointerDown={beginResize("resize-ne")}

                />

                <CropHandle

                  className="-bottom-2 -left-2 h-4 w-4 rounded-full"

                  cursor="nesw-resize"

                  label="Coin bas-gauche"

                  onPointerDown={beginResize("resize-sw")}

                />

                <CropHandle

                  className="-bottom-2 -right-2 h-4 w-4 rounded-full"

                  cursor="nwse-resize"

                  label="Coin bas-droit"

                  onPointerDown={beginResize("resize-se")}

                />



                <CropHandle

                  className="left-1/2 top-0 h-3 w-5 -translate-x-1/2 -translate-y-1/2 rounded-sm"

                  cursor="ns-resize"

                  label="Bord haut"

                  onPointerDown={beginResize("resize-n")}

                />

                <CropHandle

                  className="bottom-0 left-1/2 h-3 w-5 -translate-x-1/2 translate-y-1/2 rounded-sm"

                  cursor="ns-resize"

                  label="Bord bas"

                  onPointerDown={beginResize("resize-s")}

                />

                <CropHandle

                  className="left-0 top-1/2 h-5 w-3 -translate-x-1/2 -translate-y-1/2 rounded-sm"

                  cursor="ew-resize"

                  label="Bord gauche"

                  onPointerDown={beginResize("resize-w")}

                />

                <CropHandle

                  className="right-0 top-1/2 h-5 w-3 translate-x-1/2 -translate-y-1/2 rounded-sm"

                  cursor="ew-resize"

                  label="Bord droit"

                  onPointerDown={beginResize("resize-e")}

                />

              </div>

            </>

          ) : null}

        </div>

      </div>



      {isStep ? (
        <p className="text-center text-xs text-foreground/45">
          Déplacez ou redimensionnez le cadre pour ajuster le dessin.
        </p>
      ) : null}

      <div
        className={cn(
          isStep ? "flex flex-col items-center gap-5" : "flex flex-wrap gap-2",
        )}
      >
        {isStep ? (
          <>
            <div className="flex flex-wrap items-center justify-center gap-x-4 gap-y-2">
              <button
                type="button"
                disabled={applying}
                className="rounded-button border border-border/60 px-3 py-1.5 text-xs text-foreground/50 disabled:opacity-60"
                onClick={resetCrop}
              >
                Réinitialiser
              </button>
              <button
                type="button"
                disabled={applying}
                className="text-xs text-foreground/40 underline-offset-2 hover:text-foreground/60 hover:underline disabled:opacity-60"
                onClick={useFullImage}
              >
                Utiliser toute l&apos;image
              </button>
            </div>
            <div className="flex flex-wrap items-center justify-center gap-3">
              {!cropUsability.ok ? (
                <p className="text-xs text-muted-foreground" role="status">
                  {cropUsability.reason}
                </p>
              ) : null}
              {onCancel ? (
                <button
                  type="button"
                  disabled={applying}
                  className="rounded-button border border-border px-4 py-2.5 text-sm text-foreground/70 disabled:opacity-60"
                  onClick={onCancel}
                >
                  Annuler
                </button>
              ) : null}
              <button
                type="button"
                disabled={applying || !layout || !cropUsability.ok}
                className={cn(
                  "min-w-[8rem] rounded-button border border-foreground bg-foreground px-5 py-2.5 text-sm font-medium text-surface",
                  ds.transition,
                  (applying || !layout || !cropUsability.ok) && "cursor-not-allowed opacity-60",
                )}
                onClick={() => onApply(clampImageCrop(crop))}
              >
                {applying ? "Validation…" : "Continuer"}
              </button>
            </div>
          </>
        ) : (
          <>
            <button
              type="button"
              disabled={applying || !layout}
              className={cn(
                "rounded-button border border-foreground bg-foreground px-5 py-2.5 text-sm font-medium text-surface",
                ds.transition,
                (applying || !layout) && "cursor-not-allowed opacity-60",
              )}
              onClick={() => onApply(clampImageCrop(crop))}
            >
              {applying ? "Validation…" : "Appliquer le recadrage"}
            </button>
            {onCancel ? (
              <button
                type="button"
                disabled={applying}
                className="rounded-button border border-border px-4 py-2 text-sm text-foreground/70 disabled:opacity-60"
                onClick={onCancel}
              >
                Annuler
              </button>
            ) : null}
          </>
        )}
      </div>

    </div>

  );

}


