import { Button } from "../ui/button";

interface GenerateButtonProps {
  loading: boolean;
  disabled: boolean;
  onClick: () => void;
}

export function GenerateButton({ loading, disabled, onClick }: GenerateButtonProps) {
  return (
    <Button onClick={onClick} disabled={disabled || loading} className="w-full md:w-auto">
      {loading ? "Generating" : "Generate"}
    </Button>
  );
}
