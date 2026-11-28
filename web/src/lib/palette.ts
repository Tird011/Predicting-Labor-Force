import type { Sex } from "@/api/types";
import { useTheme } from "./theme";

export interface Palette {
  male: string;
  female: string;
  ink: string;
  ink2: string;
  ink3: string;
  grid: string;
  axis: string;
  surface: string;
  glow: boolean;
}

const DARK: Palette = {
  male: "#3a9fe0", female: "#e8528f", ink: "#f5f5f7", ink2: "#a1a1a6", ink3: "#86868b",
  grid: "rgba(255,255,255,0.07)", axis: "rgba(255,255,255,0.2)", surface: "#1c1c1e", glow: true,
};

const LIGHT: Palette = {
  male: "#1f7fd1", female: "#d63a7a", ink: "#1d1d1f", ink2: "#515154", ink3: "#6e6e73",
  grid: "rgba(0,0,0,0.07)", axis: "rgba(0,0,0,0.2)", surface: "#ffffff", glow: false,
};

export function usePalette(): Palette {
  return useTheme().theme === "dark" ? DARK : LIGHT;
}

export const sexColor = (p: Palette, sex: Sex) => (sex === "Male" ? p.male : p.female);
export const glowFilter = (p: Palette, color: string) => (p.glow ? `drop-shadow(0 0 6px ${color}aa)` : "none");
