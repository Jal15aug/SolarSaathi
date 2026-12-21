import React, { createContext, useContext, useState } from "react";
import { api } from "../lib/api";

interface DemoCtxValue {
  demoMode: boolean;
  demoLoading: boolean;
  demoBundle: any | null;
  demoError: string | null;
  toggleDemoMode: () => Promise<void>;
  enableDemoMode: () => Promise<any | null>;
  tourOpen: boolean;
  tourStep: number;
  openTour: () => void;
  closeTour: () => void;
  setTourStep: (step: number) => void;
}

const DemoContext = createContext<DemoCtxValue>({
  demoMode: false,
  demoLoading: false,
  demoBundle: null,
  demoError: null,
  toggleDemoMode: async () => {},
  enableDemoMode: async () => null,
  tourOpen: false,
  tourStep: 0,
  openTour: () => {},
  closeTour: () => {},
  setTourStep: () => {},
});

export function DemoProvider({ children }: { children: React.ReactNode }) {
  const [demoMode, setDemoMode] = useState(false);
  const [demoLoading, setDemoLoading] = useState(false);
  const [demoBundle, setDemoBundle] = useState<any | null>(null);
  const [demoError, setDemoError] = useState<string | null>(null);
  const [tourOpen, setTourOpen] = useState(false);
  const [tourStep, setTourStep] = useState(0);

  const fetchBundle = async () => {
    if (demoBundle) return demoBundle;
    setDemoLoading(true);
    setDemoError(null);
    try {
      const data = await api.demoBundle();
      setDemoBundle(data);
      return data;
    } catch (e: any) {
      setDemoError(e?.message || "Failed to load demo bundle.");
      return null;
    } finally {
      setDemoLoading(false);
    }
  };

  const enableDemoMode = async () => {
    const bundle = await fetchBundle();
    if (bundle) setDemoMode(true);
    return bundle;
  };

  const toggleDemoMode = async () => {
    if (demoMode) {
      setDemoMode(false);
      return;
    }
    await enableDemoMode();
  };

  return (
    <DemoContext.Provider
      value={{
        demoMode,
        demoLoading,
        demoBundle,
        demoError,
        toggleDemoMode,
        enableDemoMode,
        tourOpen,
        tourStep,
        openTour: () => {
          setTourStep(0);
          setTourOpen(true);
        },
        closeTour: () => setTourOpen(false),
        setTourStep,
      }}
    >
      {children}
    </DemoContext.Provider>
  );
}

export function useDemo() {
  return useContext(DemoContext);
}
