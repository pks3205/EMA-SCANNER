/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          950: "#07090d",
          900: "#0b1017",
          850: "#10161f",
          800: "#151c27",
          700: "#1c2533",
          600: "#243044",
        },
        line: "#243044",
        gold: {
          DEFAULT: "#d4b36a",
          dim: "#9a7d3e",
        },
        bull: "#3ecf8e",
        bear: "#f07178",
        warn: "#e6b450",
        ice: "#7dc4ff",
      },
      fontFamily: {
        sans: ["DM Sans", "Segoe UI", "system-ui", "sans-serif"],
        mono: ["IBM Plex Mono", "ui-monospace", "monospace"],
      },
      boxShadow: {
        panel: "0 0 0 1px rgba(36,48,68,0.9), 0 12px 40px rgba(0,0,0,0.35)",
      },
    },
  },
  plugins: [],
};
