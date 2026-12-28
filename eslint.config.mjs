import next from "eslint-config-next/core-web-vitals";
import typescript from "eslint-config-next/typescript";
const config = [
  ...next,
  ...typescript,
  {
    rules: {
      "@next/next/no-img-element": "off",
      "react/no-unescaped-entities": "off",
    },
  },
];
export default config;
