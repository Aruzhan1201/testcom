import { Card } from "../ui/card";

interface SvgPanelProps {
  title: string;
  svg: string;
  testId: string;
}

export function SvgPanel({ title, svg, testId }: SvgPanelProps) {
  return (
    <Card data-testid={testId}>
      <p className="m-0 mb-2 text-[10px] uppercase">{title}</p>
      <div className="w-full overflow-auto border border-black p-1" dangerouslySetInnerHTML={{ __html: svg }} />
    </Card>
  );
}
