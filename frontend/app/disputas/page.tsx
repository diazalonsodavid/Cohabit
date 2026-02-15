import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";

export default function DisputesPage() {
  return (
    <section className="space-y-4 animate-rise">
      <Card className="space-y-3">
        <h2 className="font-bold">Reportar review</h2>
        <Input placeholder="ID review" />
        <Input placeholder="Motivo" />
        <Textarea rows={3} placeholder="Tu versión (derecho a réplica)" />
        <Button className="w-full">Abrir disputa</Button>
      </Card>

      <Card className="space-y-2">
        <div className="flex items-center justify-between">
          <p className="font-semibold">Estado de disputa #D-129</p>
          <Badge className="border-amber-300 bg-amber-100 text-amber-700">En revisión</Badge>
        </div>
        <p className="text-sm text-muted">Última actualización: moderación revisará evidencias y resolverá.</p>
      </Card>
    </section>
  );
}
