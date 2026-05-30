/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#17202A",
        panel: "#F8FAFC",
        signal: "#0F766E",
        amberline: "#B45309"
      }
    }
  },
  plugins: []
};

