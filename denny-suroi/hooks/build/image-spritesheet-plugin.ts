import type { SpritesheetData } from "pixi.js";
import type { Plugin } from "vite";

export interface ImageSpritesheetImporter {
    readonly importSpritesheet: (name: string) => Promise<{ readonly spritesheets: SpritesheetData[] }>
}

// Keep the upstream virtual imports and let Vite split out each resolution.
export function imageSpritesheet(): Plugin {
    const prefix = "virtual:image-spritesheets-importer-";
    return {
        name: "suroi-local-atlas",
        resolveId(id) {
            if (id === prefix + "high-res" || id === prefix + "low-res") return "\0" + id;
        },
        load(id) {
            if (!id.startsWith("\0" + prefix)) return;
            const resolution = id.endsWith("high-res") ? "high" : "low";
            return `import spritesheets from "/vite/plugins/${resolution}.json";
                    export async function importSpritesheet() { return { spritesheets }; }`;
        }
    };
}
