import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";

const breakdown = [
  { label: "Pagos", score: 92 },
  { label: "Limpieza", score: 77 },
  { label: "Ruido", score: 81 },
  { label: "Normas", score: 86 },
  { label: "Comunicación", score: 89 },
];

export default function ProfilePage({ params }: { params: { id: string } }) {
  return (
    <section className="space-y-4 animate-rise">
      <Card className="space-y-3">
        <div className="flex items-start justify-between">
          <div>
            <p className="text-sm text-muted">Perfil público</p>
            <h2 className="text-xl font-bold">@{params.id}</h2>
          </div>
          <Badge>Score 85/100</Badge>
        </div>
        <p className="text-sm text-muted">12 reviews verificadas publicadas</p>
      </Card>

      <Card className="space-y-3">
        <h3 className="font-bold">Breakdown</h3>
        {breakdown.map((item) => (
          <div key={item.label} className="space-y-1">
            <div className="flex items-center justify-between text-sm">
              <span>{item.label}</span>
              <span className="font-semibold">{item.score}</span>
            </div>
            <Progress value={item.score} />
          </div>
        ))}
      </Card>
    </section>
  );
}
