import { Input } from "../ui/input";
import { structuredPlaceholders } from "../../lib/defaults";
import type { StructuredInput } from "../../lib/types";

interface StructuredFormProps {
  value: StructuredInput;
  onChange: (next: StructuredInput) => void;
}

const fields: Array<{ key: keyof StructuredInput; label: string; type?: "text" | "number" }> = [
  { key: "mass_te", label: "Mass (Te)", type: "number" },
  { key: "legs", label: "Legs (1-4)", type: "number" },
  { key: "safety_factor", label: "Safety Factor", type: "number" },
  { key: "material_type", label: "Material Type" },
  { key: "safety_standard", label: "Safety Standard" },
  { key: "useful_length_m", label: "Useful Length (m)", type: "number" },
  { key: "wire_rope_diameter_mm", label: "Wire Rope Diameter (mm)", type: "number" },
  { key: "rope_construction", label: "Rope Construction" },
  { key: "rope_type", label: "Rope Type" },
  { key: "steel_grade", label: "Steel Grade/Tensile Strength" },
  { key: "fitting_hardware", label: "Fitting/Hardware" },
  { key: "end_termination", label: "End Termination" },
  { key: "sling_angle_deg", label: "Sling Angle", type: "number" },
  { key: "additional_marking", label: "Additional Marking" },
];

function updateValue(value: StructuredInput, key: keyof StructuredInput, raw: string): StructuredInput {
  if (raw === "") {
    const next = { ...value };
    delete next[key];
    return next;
  }

  if (["mass_te", "legs", "safety_factor", "useful_length_m", "wire_rope_diameter_mm", "sling_angle_deg"].includes(key)) {
    return { ...value, [key]: Number(raw) };
  }

  return { ...value, [key]: raw };
}

export function StructuredForm({ value, onChange }: StructuredFormProps) {
  return (
    <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
      {fields.map((field) => (
        <div key={field.key} className="space-y-1">
          <label htmlFor={field.key}>{field.label}</label>
          <Input
            id={field.key}
            type={field.type ?? "text"}
            placeholder={structuredPlaceholders[field.key] ?? ""}
            value={(value[field.key] as string | number | undefined) ?? ""}
            onChange={(event) => onChange(updateValue(value, field.key, event.target.value))}
          />
        </div>
      ))}

      <div className="space-y-1">
        <label htmlFor="galvanized">Galvanized</label>
        <select
          id="galvanized"
          className="h-8 w-full border-0 border-b border-black bg-white px-0 outline-none"
          value={value.galvanized === undefined ? "" : value.galvanized ? "true" : "false"}
          onChange={(event) => {
            const raw = event.target.value;
            if (!raw) {
              const next = { ...value };
              delete next.galvanized;
              onChange(next);
              return;
            }
            onChange({ ...value, galvanized: raw === "true" });
          }}
        >
          <option value="">Optional</option>
          <option value="true">Yes</option>
          <option value="false">No</option>
        </select>
      </div>
    </div>
  );
}
