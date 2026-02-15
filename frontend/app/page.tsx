import Link from "next/link";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";

export default function OnboardingPage() {
  return (
    <section className="space-y-4 animate-rise">
      <Card className="space-y-3">
        <Badge>Solo convivencia real</Badge>
        <h2 className="text-lg font-bold">Cómo funciona el diferencial</h2>
        <ol className="space-y-2 text-sm text-muted">
          <li>1. Te unes a un hogar con invitación y aceptación verificadas.</li>
          <li>2. Al terminar convivencia, cada parte envía su review.</li>
          <li>3. Doble ciego: se publica al recibir ambas o tras 14 días.</li>
        </ol>
      </Card>

      <Card className="space-y-3">
        <h3 className="font-bold">Privacidad by design</h3>
        <p className="text-sm text-muted">
          Renta/ingresos se guardan solo como rangos internos y nunca se exponen en el perfil público.
        </p>
      </Card>

      <div className="grid grid-cols-2 gap-3">
        <Link href="/hogar">
          <Button className="w-full">Crear / Unirme</Button>
        </Link>
        <Link href="/reviews/nueva">
          <Button variant="outline" className="w-full">
            Escribir review
          </Button>
        </Link>
      </div>
    </section>
  );
}
