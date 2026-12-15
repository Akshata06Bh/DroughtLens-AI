export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        forest: "#174D3C",
        sage: "#789C85",
        surface: "#F5F7F4",
        ink: "#172B24",
        muted: "#64748B",
        borderSoft: "#E2E8E3",
        amberAccent: "#D97706",
        riskLow: "#2E8B57",
        riskMod: "#E5A000",
        riskHigh: "#C2413B",
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
      },
    },
  },
  plugins: [],
};
