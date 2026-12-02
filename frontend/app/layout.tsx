import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Estacionamiento inteligente",
  description: "Estado en tiempo real de los lugares de un estacionamiento",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="es" className="h-full antialiased">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        {/* eslint-disable-next-line @next/next/no-page-custom-font */}
        <link
          rel="stylesheet"
          href="https://fonts.googleapis.com/css2?family=Sora:wght@400;600;800&display=swap"
        />
      </head>
      <body className="min-h-full">{children}</body>
    </html>
  );
}
