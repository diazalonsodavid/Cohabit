import type { Metadata } from "next";
import Link from "next/link";

import "./globals.css";

export const metadata: Metadata = {
  title: "Cohabit MVP",
  description: "Reputación verificada para compañeros de piso",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="es">
      <body>
        <main>
          <header className="mb-6 animate-rise">
            <p className="text-xs font-semibold uppercase tracking-[0.16em] text-cyan-700">Cohabit</p>
            <h1 className="text-2xl font-extrabold">Reputación verificada de convivencia</h1>
          </header>
          {children}
        </main>

        <nav className="fixed bottom-0 left-0 right-0 border-t border-line bg-white/95 backdrop-blur">
          <div className="mx-auto flex max-w-[480px] justify-around px-3 py-3 text-xs font-semibold text-muted">
            <Link href="/">Onboarding</Link>
            <Link href="/hogar">Hogar</Link>
            <Link href="/reviews/nueva">Review</Link>
            <Link href="/disputas">Disputas</Link>
            <Link href="/perfil/demo">Perfil</Link>
          </div>
        </nav>
      </body>
    </html>
  );
}
