import { useMemo, useState } from "react";
import { InputTabs } from "./components/config/InputTabs";
import { GenerateButton } from "./components/config/GenerateButton";
import { LoadingBar } from "./components/output/LoadingBar";
import { SWLBadge } from "./components/output/SWLBadge";
import { SpecCard } from "./components/output/SpecCard";
import { ComponentList } from "./components/output/ComponentList";
import { SvgPanel } from "./components/output/SvgPanel";
import { configure } from "./lib/api";
import type { ConfigureMode, ConfigureResponse, StructuredInput } from "./lib/types";

export default function App() {
  const [mode, setMode] = useState<ConfigureMode>("structured");
  const [structured, setStructured] = useState<StructuredInput>({});
  const [freeText, setFreeText] = useState<string>("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string>("");
  const [result, setResult] = useState<ConfigureResponse | null>(null);

  const canGenerate = useMemo(() => {
    if (mode === "free_text") {
      return freeText.trim().length > 0;
    }
    return true;
  }, [mode, freeText]);

  async function handleGenerate() {
    setLoading(true);
    setError("");
    setResult(null);

    try {
      const payload = mode === "structured" ? { mode, structured } : { mode, free_text: freeText };
      const response = await configure(payload);
      setResult(response);
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Unknown error");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main
      data-testid="app-root"
      className="mx-auto max-w-6xl px-4 py-5"
      style={{ fontFamily: "IBM Plex Mono, SFMono-Regular, Menlo, monospace" }}
    >
      <h1 className="mb-4 text-[14px] uppercase tracking-wide">Sling Configurator</h1>

      <section className="space-y-4 border border-black p-3">
        <InputTabs
          mode={mode}
          structured={structured}
          freeText={freeText}
          onModeChange={setMode}
          onStructuredChange={setStructured}
          onFreeTextChange={setFreeText}
        />

        <GenerateButton loading={loading} disabled={!canGenerate} onClick={handleGenerate} />
        {loading ? <LoadingBar /> : null}
        {error ? <p className="m-0 border border-black p-2">{error}</p> : null}
      </section>

      {result ? (
        <section aria-label="Output" className="mt-4 space-y-3">
          <SWLBadge value={result.swl} />
          <SpecCard label={result.spec_label} />
          <ComponentList items={result.components} />
          <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
            <SvgPanel testId="component-svg-panel" title="Component Detail" svg={result.component_svg} />
            <SvgPanel testId="assembly-svg-panel" title="Full Assembly" svg={result.assembly_svg} />
          </div>
        </section>
      ) : null}
    </main>
  );
}
