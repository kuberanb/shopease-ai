import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTypescript from "eslint-config-next/typescript";
import prettier from "eslint-config-prettier/flat";

export default defineConfig([
  ...nextVitals,
  ...nextTypescript,
  prettier,
  globalIgnores([".next/**", "node_modules/**", "coverage/**", "next-env.d.ts"]),
  {
    rules: {
      "no-console": "error",
      "@typescript-eslint/no-explicit-any": "error",
      "@typescript-eslint/ban-ts-comment": "error",
      "react/no-danger": "error",
      // A name that starts with _ is a parameter that is deliberately not used.
      "@typescript-eslint/no-unused-vars": ["warn", { argsIgnorePattern: "^_" }],
      // Colors come from the theme only. A value such as bg-[#fff] would bypass it.
      "no-restricted-syntax": [
        "error",
        {
          selector: "Literal[value=/\\[#[0-9a-fA-F]{3,8}\\]/]",
          message: "Use a color from the theme in globals.css, not a hex value.",
        },
        {
          selector: "TemplateElement[value.raw=/\\[#[0-9a-fA-F]{3,8}\\]/]",
          message: "Use a color from the theme in globals.css, not a hex value.",
        },
      ],
    },
  },
  {
    // The one place that may insert HTML: JSON for search engines, with "<" escaped.
    files: ["src/features/catalog/components/product-json-ld.tsx"],
    rules: { "react/no-danger": "off" },
  },
]);
