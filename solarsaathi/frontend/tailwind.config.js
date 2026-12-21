/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#0B1F33",
          900: "#102A43",
          800: "#1A3654",
          700: "#24476B",
        },
        solar: {
          amber: "#F5A623",
          yellow: "#FFC857",
          green: "#16865B",
          teal: "#148A8A",
        },
        emerald: {
          700: "#126E4B",
          600: "#16865B",
          500: "#1D9E6C",
          400: "#3AB886",
          50: "#EAF6F1",
        },
        status: {
          positive: "#16865B",
          warning: "#C27B13",
          error: "#D64545",
          info: "#3478C4",
        },
        canvas: "#F5F7FA",
        surface: {
          DEFAULT: "#FFFFFF",
          secondary: "#EEF2F6",
        },
        ink: {
          DEFAULT: "#172B4D",
          secondary: "#52647A",
          muted: "#8190A5",
        },
        line: "#E3E9F0",
        dark: {
          bg: "#0B1220",
          surface: "#111C2E",
          secondary: "#162338",
          border: "#22314A",
        },
      },
      fontFamily: {
        sans: ["Inter", "'Noto Sans Oriya'", "'Segoe UI'", "system-ui", "sans-serif"],
        mono: ["'JetBrains Mono'", "ui-monospace", "SFMono-Regular", "monospace"],
      },
      boxShadow: {
        card: "0 1px 2px rgba(16,42,67,0.04)",
        elevated: "0 4px 16px rgba(16,42,67,0.08)",
      },
    },
  },
  plugins: [],
};
