import { resolve } from "node:path"
import { defineConfig } from "vite"
import wasm from "vite-plugin-wasm"

export default defineConfig({
  plugins: [wasm()],
  resolve: {
    alias: {
      "@": resolve("src"),
      "next/navigation": resolve("navigation.ts"),
      "next/link": resolve("link.ts"),
      "next/image": resolve("image.tsx"),
    },
  },
  worker: { format: "es" },
  build: { target: "es2022", reportCompressedSize: false },
  // OpenCut uses Next's client component directives. They are redundant here.
  logLevel: "error",
})
