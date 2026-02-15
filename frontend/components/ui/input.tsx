import { InputHTMLAttributes } from "react";

import { cn } from "@/lib/utils";

export function Input(props: InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      {...props}
      className={cn(
        "h-11 w-full rounded-xl border border-line bg-white px-3 text-sm text-text outline-none",
        "focus:border-accent focus:ring-2 focus:ring-cyan-100",
        props.className
      )}
    />
  );
}
