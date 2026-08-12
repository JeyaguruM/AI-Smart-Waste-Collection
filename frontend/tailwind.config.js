/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        darkBg: "#0b0f19",
        cardBg: "rgba(17, 24, 39, 0.7)",
        primaryBlue: "#38bdf8",
        primaryPurple: "#a855f7",
        primaryGreen: "#10b981",
        alertRed: "#ef4444",
        alertOrange: "#f97316",
        alertYellow: "#eab308"
      },
      fontFamily: {
        outfit: ["Outfit", "sans-serif"]
      }
    },
  },
  plugins: [],
}
