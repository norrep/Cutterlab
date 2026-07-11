"use client";

import { Suspense, useCallback, useEffect, useRef, useState } from "react";
import { useLoader } from "@react-three/fiber";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { STLLoader } from "three/examples/jsm/loaders/STLLoader.js";
import { ProductModel } from "@/features/product-viewer/model/ProductModel";
import { isGlbUrl } from "@/features/product-viewer/model/preview-asset-utils";

interface ModelSlot {
  url: string;
  key: string;
}

interface ProductModelSwapProps {
  modelUrl: string;
  modelRevision: number;
  /** Premier modèle affiché — active ombre, caméra, Atelier Reveal. */
  onReady: () => void;
  /** GLB remplacé silencieusement — rafraîchit layout Atelier sans reset caméra. */
  onSwap?: () => void;
  /** GLB affiché et synchronisé avec modelRevision (swap ou déjà à jour). */
  onSettled?: (modelRevision: number) => void;
}

function PendingModelLoader({
  slot,
  onLoaded,
}: {
  slot: ModelSlot;
  onLoaded: () => void;
}) {
  return (
    <ProductModel
      modelUrl={slot.url}
      attachToStore={false}
      onReady={onLoaded}
    />
  );
}

/**
 * Sprint 5.4 — charge le GLB suivant en arrière-plan, conserve l'ancien visible,
 * swap silencieux sans remount du Canvas ni chute de modelReady.
 */
export function ProductModelSwap({
  modelUrl,
  modelRevision,
  onReady,
  onSwap,
  onSettled,
}: ProductModelSwapProps) {
  const loadKey = `${modelUrl}@${modelRevision}`;
  const [displayed, setDisplayed] = useState<ModelSlot>(() => ({
    url: modelUrl,
    key: loadKey,
  }));
  const [pending, setPending] = useState<ModelSlot | null>(null);
  const initialReadyRef = useRef(false);
  const settledKeyRef = useRef<string | null>(null);
  const modelRevisionRef = useRef(modelRevision);
  modelRevisionRef.current = modelRevision;

  const notifySettled = useCallback(() => {
    if (loadKey !== displayed.key) return;
    if (settledKeyRef.current === loadKey) return;
    settledKeyRef.current = loadKey;
    onSettled?.(modelRevisionRef.current);
  }, [displayed.key, loadKey, onSettled]);

  useEffect(() => {
    if (loadKey === displayed.key) {
      setPending(null);
      notifySettled();
      return;
    }
    settledKeyRef.current = null;
    setPending({ url: modelUrl, key: loadKey });
  }, [displayed.key, loadKey, modelUrl, notifySettled]);

  useEffect(() => {
    if (!pending?.url) return;
    if (isGlbUrl(pending.url)) {
      useLoader.preload(GLTFLoader, pending.url);
    } else {
      useLoader.preload(STLLoader, pending.url);
    }
  }, [pending?.url]);

  const handleDisplayedReady = useCallback(() => {
    if (initialReadyRef.current) return;
    initialReadyRef.current = true;
    onReady();
  }, [onReady]);

  const handlePendingReady = useCallback(() => {
    if (!pending) return;
    const next = pending;
    setDisplayed(next);
    setPending(null);
    onSwap?.();
    settledKeyRef.current = next.key;
    onSettled?.(modelRevisionRef.current);
  }, [onSettled, onSwap, pending]);

  return (
    <>
      <ProductModel
        key={displayed.key}
        modelUrl={displayed.url}
        attachToStore
        onReady={handleDisplayedReady}
      />
      {pending ? (
        <group visible={false} name="ProductModelPending">
          <Suspense fallback={null}>
            <PendingModelLoader slot={pending} onLoaded={handlePendingReady} />
          </Suspense>
        </group>
      ) : null}
    </>
  );
}
