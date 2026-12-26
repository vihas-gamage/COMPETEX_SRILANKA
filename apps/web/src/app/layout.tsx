import type { Metadata, Viewport } from "next";
import "./globals.css";
import { AppProviders } from "@/components/providers/AppProviders";
import { Navbar } from "@/components/layout/Navbar";
import { Footer } from "@/components/layout/Footer";
import { CommandPalette } from "@/components/search/CommandPalette";

const SITE_URL = process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000";

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: {
    default: "COMPETEX Sri Lanka — Every Competition. One Destination.",
    template: "%s | COMPETEX Sri Lanka",
  },
  description:
    "Discover verified hackathons, olympiads, startup challenges, robotics, creative and esports competitions across Sri Lanka with accurate Asia/Colombo deadlines and traceable official sources.",
  openGraph: {
    type: "website",
    locale: "en_LK",
    siteName: "COMPETEX Sri Lanka",
    title: "COMPETEX Sri Lanka — Discover. Compete. Achieve.",
    description:
      "One trusted destination for Sri Lankan school students, undergraduates, graduates and innovators to discover verified competitions.",
  },
  twitter: {
    card: "summary_large_image",
    title: "COMPETEX Sri Lanka — Every Competition. One Destination.",
    description: "Discover verified competitions across Sri Lanka with accurate Colombo deadlines.",
  },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#0e1320",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" data-theme="dark" suppressHydrationWarning>
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          rel="stylesheet"
          href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@600;700&family=Noto+Sans+Sinhala:wght@400;600;700&family=Noto+Sans+Tamil:wght@400;600;700&display=swap"
        />
      </head>
      <body className="min-h-screen flex flex-col font-sans bg-bg text-fg antialiased">
        <a
          href="#main-content"
          className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:px-4 focus:py-2 focus:rounded-sm focus:bg-accent focus:text-white"
        >
          Skip to main content
        </a>
        <AppProviders>
          <Navbar />
          <CommandPalette />
          <main id="main-content" className="flex-1">
            {children}
          </main>
          <Footer />
        </AppProviders>
      </body>
    </html>
  );
}
