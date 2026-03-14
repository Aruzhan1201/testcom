import type { ComponentItem } from "../../lib/types";
import { Card } from "../ui/card";

interface ComponentListProps {
  items: ComponentItem[];
}

export function ComponentList({ items }: ComponentListProps) {
  return (
    <Card>
      <p className="m-0 mb-2 text-[10px] uppercase">Components</p>
      <ul className="m-0 list-none space-y-1 p-0">
        {items.map((item, index) => (
          <li key={`${item.name}-${index}`} className="flex items-start justify-between gap-2 border-b border-gray-300 pb-1">
            <span>{item.name}</span>
            <span>{item.spec}</span>
            <span>QTY: {item.qty}</span>
          </li>
        ))}
      </ul>
    </Card>
  );
}
