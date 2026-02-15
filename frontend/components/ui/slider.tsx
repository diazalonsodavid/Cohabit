import { InputHTMLAttributes } from "react";

export function Slider(props: InputHTMLAttributes<HTMLInputElement>) {
  return <input type="range" min={0} max={100} step={1} className="h-2 w-full accent-cyan-600" {...props} />;
}
