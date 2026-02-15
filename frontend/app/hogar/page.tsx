import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

export default function HouseholdPage() {
  return (
    <section className="space-y-4 animate-rise">
      <Card className="space-y-3">
        <h2 className="font-bold">Crear hogar</h2>
        <Input placeholder="Nombre del hogar" />
        <Button className="w-full">Crear hogar</Button>
      </Card>

      <Card className="space-y-3">
        <h2 className="font-bold">Unirme a hogar</h2>
        <Input placeholder="Código de invitación" />
        <Button variant="outline" className="w-full">
          Aceptar invitación
        </Button>
      </Card>

      <Card className="space-y-2">
        <p className="text-sm font-semibold">Estado del hogar</p>
        <p className="text-sm text-muted">Miembros verificados: 3</p>
        <p className="text-sm text-muted">Convivencia: activa</p>
      </Card>
    </section>
  );
}
