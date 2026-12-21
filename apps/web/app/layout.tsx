import type { Metadata } from "next";
import { IBM_Plex_Sans } from "next/font/google";
import "./globals.css";
import { Disclaimer } from "@/components/Disclaimer";
import { Footer } from "@/components/Footer";
import { Header } from "@/components/Header";

const plex = IBM_Plex_Sans({ subsets: ["latin"], weight: ["400", "500", "600"], variable: "--font-plex" });

export const metadata: Metadata = {
  title: "Vigilancia experimental de tornados y trombas · Los Lagos",
  description: "Herramienta experimental de apoyo a la prevención. No reemplaza a la DMC ni al SENAPRED.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="es-CL" className={plex.variable}>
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
