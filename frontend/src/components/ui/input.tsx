import type { InputHTMLAttributes } from "react";
import { cn } from "../../lib/utils";

export function Input({ className, ...props }: InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      className={cn("h-8 w-full border-0 border-b border-black bg-white px-0 outline-none", className)}
      {...props}
    />
  );
}
