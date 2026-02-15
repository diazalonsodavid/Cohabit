import { ButtonHTMLAttributes } from "react";

import { cn } from "@/lib/utils";

type Props = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "ghost" | "outline";
};

export function Button({ className, variant = "primary", ...props }: Props) {
  return (
    <button
      className={cn(
        "inline-flex items-center justify-center rounded-xl px-4 py-2 text-sm font-semibold transition",
        variant === "primary" && "bg-accent text-white hover:opacity-90",
        variant === "outline" && "border border-line bg-white text-text hover:bg-slate-50",
        variant === "ghost" && "text-text hover:bg-slate-100",
        className
      )}
      {...props}
    />
  );
}
