import js from "@eslint/js";
import react from "eslint-plugin-react";
import jsxA11y from "eslint-plugin-jsx-a11y";
import nounsanitized from "eslint-plugin-no-unsanitized";
import globals from "globals";

export default [
  // Never lint build output or dependencies.
  { ignores: ["dist/**", "node_modules/**", "coverage/**"] },
  js.configs.recommended,
  jsxA11y.flatConfigs.recommended,
  {
    files: ["**/*.{js,jsx}"],
    languageOptions: {
      ecmaVersion: "latest",
      sourceType: "module",
      parserOptions: { ecmaFeatures: { jsx: true } },
      globals: { ...globals.browser },
    },
    plugins: { react, "no-unsanitized": nounsanitized },
    settings: { react: { version: "detect" } },
    rules: {
      // Recognise components referenced in JSX as "used".
      "react/jsx-uses-vars": "error",
      "react/jsx-uses-react": "error",
      // React 17+ JSX transform — no need to import React in scope.
      "react/react-in-jsx-scope": "off",
      // XSS hardening (SR-09): forbid dangerouslySetInnerHTML and raw DOM sinks.
      "react/no-danger": "error",
      "no-unsanitized/method": "error",
      "no-unsanitized/property": "error",
    },
  },
  {
    // Vitest provides these as globals (vite.config.js -> test.globals: true).
    files: ["**/*.test.{js,jsx}", "src/test/**"],
    languageOptions: {
      globals: {
        test: "readonly",
        expect: "readonly",
        describe: "readonly",
        it: "readonly",
        beforeEach: "readonly",
        afterEach: "readonly",
        vi: "readonly",
      },
    },
  },
];
