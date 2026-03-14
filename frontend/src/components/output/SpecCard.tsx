import { Card } from "../ui/card";

interface SpecCardProps {
  label: string;
}

export function SpecCard({ label }: SpecCardProps) {
  return (
    <Card>
      <p className="m-0 text-[11px]">{label}</p>
    </Card>
  );
}
