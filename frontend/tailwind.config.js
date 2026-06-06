/** @type {import('tailwindcss').Config} */
/**
 * 心理健康分析 · Therapeutic Minimalism
 * 主色 #A8DADC · 米白 #F1FAEE · 淡紫 #CDB4DB · 柔蓝 #89C2D9 · 警示 #E5989B
 */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: [
          "Inter",
          "Roboto",
          "Noto Sans SC",
          "PingFang SC",
          "system-ui",
          "sans-serif",
        ],
      },
      fontWeight: {
        normal: "400",
        medium: "500",
        semibold: "600",
      },
      borderRadius: {
        "2xl": "1rem",
        "3xl": "1.25rem",
      },
      colors: {
        healing: {
          cream: "#F1FAEE",
          mint: "#A8DADC",
          lilac: "#CDB4DB",
          sky: "#89C2D9",
          warn: "#E5989B",
          text: "#3d4a48",
          muted: "#6e7876",
          palegreen: "#e8f2ee",
        },
      },
      boxShadow: {
        soft: "0 6px 28px rgba(61, 74, 72, 0.045), inset 0 1px 0 rgba(255, 255, 255, 0.45)",
        "soft-md": "0 10px 36px rgba(61, 74, 72, 0.065), inset 0 1px 0 rgba(255, 255, 255, 0.35)",
        "soft-lg":
          "0 14px 44px rgba(61, 74, 72, 0.08), inset 0 1px 0 rgba(255, 255, 255, 0.38)",
      },
    },
  },
  plugins: [],
};
