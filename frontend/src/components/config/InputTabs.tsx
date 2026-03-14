import { Tabs, TabsContent, TabsList, TabsTrigger } from "../ui/tabs";
import type { ConfigureMode, StructuredInput } from "../../lib/types";
import { StructuredForm } from "./StructuredForm";
import { FreeTextForm } from "./FreeTextForm";

interface InputTabsProps {
  mode: ConfigureMode;
  structured: StructuredInput;
  freeText: string;
  onModeChange: (mode: ConfigureMode) => void;
  onStructuredChange: (value: StructuredInput) => void;
  onFreeTextChange: (value: string) => void;
}

export function InputTabs({
  mode,
  structured,
  freeText,
  onModeChange,
  onStructuredChange,
  onFreeTextChange,
}: InputTabsProps) {
  return (
    <Tabs value={mode} onValueChange={(value) => onModeChange(value as ConfigureMode)}>
      <TabsList className="mb-4 flex border border-black">
        <TabsTrigger
          value="structured"
          className="flex-1 border-r border-black px-3 py-2 text-[10px] uppercase data-[state=active]:bg-black data-[state=active]:text-white"
        >
          Structured
        </TabsTrigger>
        <TabsTrigger
          value="free_text"
          className="flex-1 px-3 py-2 text-[10px] uppercase data-[state=active]:bg-black data-[state=active]:text-white"
        >
          Free Text
        </TabsTrigger>
      </TabsList>

      <TabsContent value="structured">
        <StructuredForm value={structured} onChange={onStructuredChange} />
      </TabsContent>
      <TabsContent value="free_text">
        <FreeTextForm value={freeText} onChange={onFreeTextChange} />
      </TabsContent>
    </Tabs>
  );
}
