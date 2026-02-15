import { TextareaHTMLAttributes } from "react";

import { cn } from "@/lib/utils";

export function Textarea(props: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return (
    <textarea
      {...props}
      className={cn(
        "w-full rounded-xl border border-line bg-white px-3 py-2 text-sm text-text outline-none",
        "focus:border-accent focus:ring-2 focus:ring-cyan-100",
        props.className
      )}
    />
  );
}
