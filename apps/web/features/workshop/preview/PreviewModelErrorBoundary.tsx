"use client";

import { Component, type ErrorInfo, type ReactNode } from "react";
import { previewErrorLog } from "@/features/workshop/preview/preview-utils";

interface PreviewModelErrorBoundaryProps {
  children: ReactNode;
  fallback: ReactNode;
  onError?: (error: Error) => void;
}

interface PreviewModelErrorBoundaryState {
  hasError: boolean;
}

export class PreviewModelErrorBoundary extends Component<
  PreviewModelErrorBoundaryProps,
  PreviewModelErrorBoundaryState
> {
  state: PreviewModelErrorBoundaryState = { hasError: false };

  static getDerivedStateFromError(): PreviewModelErrorBoundaryState {
    return { hasError: true };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    previewErrorLog("STL load failed", error, info.componentStack);
    this.props.onError?.(error);
  }

  render() {
    if (this.state.hasError) return this.props.fallback;
    return this.props.children;
  }
}
