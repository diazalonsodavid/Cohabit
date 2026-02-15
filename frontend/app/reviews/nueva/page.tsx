"use client";

import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Slider } from "@/components/ui/slider";
import { Textarea } from "@/components/ui/textarea";

const defs = [
  { key: "payments", label: "Pagos", help: "Puntualidad y cumplimiento" },
  { key: "cleanliness", label: "Limpieza", help: "Orden y cuidado de espacios comunes" },
  { key: "noise", label: "Ruido", help: "Respeto de horarios y descanso" },
  { key: "rules", label: "Normas", help: "Cumplimiento de acuerdos del hogar" },
  { key: "communication", label: "Comunicación", help: "Claridad y resolución de conflictos" },
] as const;

export default function ReviewFormPage() {
  const [scores, setScores] = useState<Record<string, number>>({
    payments: 80,
    cleanliness: 80,
    noise: 80,
    rules: 80,
    communication: 80,
  });

  return (
    <section className="space-y-4 animate-rise">
      <Card className="space-y-3">
        <Badge>Doble ciego activo</Badge>
        <h2 className="font-bold">Nueva review estructurada</h2>
        <Input placeholder="ID del hogar" />
        <Input placeholder="ID del compañero/a" />
      </Card>

      <Card className="space-y-4">
        {defs.map((item) => (
          <div key={item.key} className="space-y-1">
            <div className="flex items-center justify-between text-sm">
              <span className="font-semibold">{item.label}</span>
              <span>{scores[item.key]}</span>
            </div>
            <p className="text-xs text-muted">{item.help}</p>
            <Slider
              value={scores[item.key]}
              onChange={(event) => setScores((prev) => ({ ...prev, [item.key]: Number(event.target.value) }))}
            />
          </div>
        ))}
      </Card>

      <Card className="space-y-3">
        <Input placeholder="Tags sugeridos: puntual, limpio, respetuoso" />
        <Textarea rows={4} placeholder="Texto opcional (máx 300)" />
        <Button className="w-full">Enviar review</Button>
      </Card>
    </section>
  );
}
