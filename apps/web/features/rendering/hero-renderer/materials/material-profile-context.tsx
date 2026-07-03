"use client";

import { createContext, useContext, useMemo, type ReactNode } from "react";
import {
  DEFAULT_MATERIAL_PROFILE_ID,
  getMaterialProfile,
  type MaterialProfile,
  type MaterialProfileId,
} from "@/features/rendering/hero-renderer/materials/material-profiles";

const MaterialProfileContext = createContext<MaterialProfile | null>(null);

export function MaterialProfileProvider({
  profileId = DEFAULT_MATERIAL_PROFILE_ID,
  children,
}: {
  profileId?: MaterialProfileId;
  children: ReactNode;
}) {
  const profile = useMemo(() => getMaterialProfile(profileId), [profileId]);
  return (
    <MaterialProfileContext.Provider value={profile}>{children}</MaterialProfileContext.Provider>
  );
}

export function useMaterialProfile(): MaterialProfile {
  const profile = useContext(MaterialProfileContext);
  if (!profile) {
    throw new Error("useMaterialProfile must be used within MaterialProfileProvider");
  }
  return profile;
}
