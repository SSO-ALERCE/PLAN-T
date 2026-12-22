import type { Metadata } from "next";
// Fuente autoalojada (paquete npm @fontsource, licencia OFL-1.1): la compilación no depende de Google Fonts.
import "@fontsource/ibm-plex-sans/400.css";
import "@fontsource/ibm-plex-sans/500.css";
import "@fontsource/ibm-plex-sans/600.css";
import "./globals.css";
import { Disclaimer } from "@/components/Disclaimer";
import { Footer } from "@/components/Footer";
import { Header } from "@/components/Header";

export const metadata: Metadata = {
  title: "Vigilancia experimental de tornados y trombas · Los Lagos",
  description: "Herramienta experimental de apoyo a la prevención. No reemplaza a la DMC ni al SENAPRED.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="es-CL">
      <body className="min-h-screen font-sans">
        <a href="#contenido" className="sr-only focus:not-sr-only">Saltar al contenido</a>
        <Header />
        <Disclaimer />
        <main id="contenido" className="mx-auto max-w-7xl px-4 py-4">{children}</main>
        <Footer />
      </body>
    </html>
  );
}
