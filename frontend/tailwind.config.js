/** @type {import('tailwindcss').Config} */
const token = (name) => `rgb(var(--${name}) / <alpha-value>)`;

export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        canvas: token("canvas"),
        surface: token("surface"),
        raised: token("raised"),
        line: token("line"),
        fg: token("fg"),
        muted: token("muted"),
        faint: token("faint"),
        accent: token("accent"),
        "accent-fg": token("accent-fg"),
        win: token("win"),
        loss: token("loss"),
        live: token("live"),
      },
      fontFamily: {
        sans: ["-apple-system", "BlinkMacSystemFont", "system-ui", "sans-serif"],
      },
      fontSize: {
        xs: ["var(--type-caption)", { lineHeight: "1.4" }],
        sm: ["var(--type-subheadline)", { lineHeight: "1.5" }],
        base: ["var(--type-body)", { lineHeight: "1.5" }],
        lg: ["var(--type-headline)", { lineHeight: "1.4" }],
        xl: ["var(--type-title3)", { lineHeight: "1.3" }],
        "2xl": ["var(--type-title2)", { lineHeight: "1.25" }],
        "3xl": ["var(--type-title1)", { lineHeight: "1.2" }],
        "4xl": ["var(--type-large-title)", { lineHeight: "1.15" }],
      },
      transitionTimingFunction: {
        out: "cubic-bezier(0.23, 1, 0.32, 1)",
      },
      maxWidth: {
        page: "72rem",
      },
    },
  },
  plugins: [],
};
