import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        // Palette sombre professionnelle de CryptoLab
        background: {
          DEFAULT: "#0a0a0f",
          secondary: "#12121a",
          card: "#1a1a26",
          hover: "#22223a",
        },
        border: {
          DEFAULT: "#2a2a3d",
          subtle: "#1e1e2e",
        },
        text: {
          primary: "#e8e8f0",
          secondary: "#9898b0",
          muted: "#5a5a78",
        },
        // Couleurs sémantiques
        profit: {
          DEFAULT: "#00d68f",
          dim: "#00d68f22",
        },
        loss: {
          DEFAULT: "#ff4d4d",
          dim: "#ff4d4d22",
        },
        warning: {
          DEFAULT: "#ffb347",
          dim: "#ffb34722",
        },
        // Couleur d'accent — paper trading uniquement
        paper: {
          DEFAULT: "#7c6af7",
          dim: "#7c6af722",
        },
        // Scores
        score: {
          high: "#00d68f",
          medium: "#ffb347",
          low: "#ff4d4d",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "Fira Code", "monospace"],
      },
      borderRadius: {
        DEFAULT: "8px",
        sm: "4px",
        lg: "12px",
        xl: "16px",
      },
      animation: {
        "pulse-slow": "pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite",
      },
    },
  },
  plugins: [],
};

export default config;
