/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#172b3a",
        muted: "#74828a",
        canvas: "#f6f7f5",
        brand: {
          50: "#eaf7f5",
          100: "#d0eeea",
          500: "#168a83",
          600: "#11756f",
          700: "#105d59",
          800: "#104c49",
        },
        amber: {
          50: "#fff8e9",
          100: "#f8e9bd",
          600: "#a66b08",
        },
        danger: {
          50: "#fff0ee",
          100: "#ffd8d2",
          600: "#c64637",
        },
      },
      boxShadow: {
        soft: "0 12px 32px rgba(27, 50, 62, .07)",
      },
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
};
