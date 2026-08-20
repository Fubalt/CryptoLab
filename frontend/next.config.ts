import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Éviter d'exposer des variables sensibles au frontend
  // Seules les variables préfixées NEXT_PUBLIC_ sont exposées côté client
  env: {},
  // Configuration stricte pour la sécurité
  headers: async () => [
    {
      source: "/(.*)",
      headers: [
        { key: "X-Frame-Options", value: "DENY" },
        { key: "X-Content-Type-Options", value: "nosniff" },
        { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
      ],
    },
  ],
};

export default nextConfig;
