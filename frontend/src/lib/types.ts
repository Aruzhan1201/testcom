export type ConfigureMode = "structured" | "free_text";

export interface StructuredInput {
  mass_te?: number;
  legs?: number;
  safety_factor?: number;
  material_type?: string;
  safety_standard?: string;
  useful_length_m?: number;
  wire_rope_diameter_mm?: number;
  rope_construction?: string;
  rope_type?: string;
  galvanized?: boolean;
  steel_grade?: string;
  fitting_hardware?: string;
  end_termination?: string;
  sling_angle_deg?: number;
  additional_marking?: string;
}

export interface ConfigureRequest {
  mode: ConfigureMode;
  structured?: StructuredInput;
  free_text?: string;
}

export interface ComponentItem {
  name: string;
  spec: string;
  qty: number;
}

export interface ConfigureResponse {
  components: ComponentItem[];
  swl: number;
  spec_label: string;
  component_svg: string;
  assembly_svg: string;
}
