import { useEffect } from "react";
import { ErrorState, Loading } from "@/components/ui";
import { Footer, Header } from "@/components/Chrome";
import { ShaderBackground } from "@/components/ShaderBackground";
import { usePatterns } from "@/api/queries";
import { Hero } from "@/features/hero/Hero";
import { Predictor } from "@/features/predict/Predictor";
import { GroupTimeline } from "@/features/timeline/GroupTimeline";
import { HonestCheck } from "@/features/evaluation/HonestCheck";
import { ThemeProvider } from "@/lib/theme";
import { StageProvider } from "@/state/stage";

function useShaderVeil() {
  useEffect(() => {
    const root = document.documentElement;
    const on = () => {
      const k = Math.min(1, window.scrollY / (window.innerHeight * 0.9));
      root.style.setProperty("--shader-veil", k.toFixed(3));
    };
    on();
    window.addEventListener("scroll", on, { passive: true });
    return () => window.removeEventListener("scroll", on);
  }, []);
}

function Content() {
  const patterns = usePatterns();
  useShaderVeil();

  if (patterns.isPending) return <div className="grid min-h-screen place-items-center"><Loading label="Loading the model" /></div>;
  if (patterns.isError || !patterns.data) {
    return (
      <div className="mx-auto grid min-h-screen max-w-xl place-items-center p-6">
        <ErrorState title="The prediction server did not answer" detail={(patterns.error as Error | null)?.message ?? "No data returned."} onRetry={() => patterns.refetch()} />
      </div>
    );
  }
  return (
    <StageProvider patterns={patterns.data}>
      <Header />
      <main id="top">
        <Hero />
        <Predictor />
        <GroupTimeline />
        <HonestCheck />
      </main>
      <Footer />
    </StageProvider>
  );
}

export default function App() {
  return (
    <ThemeProvider>
      <ShaderBackground />
      <Content />
    </ThemeProvider>
  );
}
