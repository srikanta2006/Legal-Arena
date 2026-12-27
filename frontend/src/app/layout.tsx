import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "LegalArena | The Living Courtroom",
  description: "An educational simulation of adversarial legal arguments and judicial review.",
  icons: { icon: "/scales.svg" },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return <html lang="en"><body>{children}</body></html>;
}
