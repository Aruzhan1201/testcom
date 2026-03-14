import { Textarea } from "../ui/textarea";

interface FreeTextFormProps {
  value: string;
  onChange: (next: string) => void;
}

export function FreeTextForm({ value, onChange }: FreeTextFormProps) {
  return (
    <div className="space-y-1">
      <label htmlFor="raw-spec">Raw Customer Spec</label>
      <Textarea
        id="raw-spec"
        placeholder="Paste customer specification text"
        value={value}
        onChange={(event) => onChange(event.target.value)}
      />
    </div>
  );
}
