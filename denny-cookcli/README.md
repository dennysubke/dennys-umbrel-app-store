# CookCLI Web on Umbrel

A recipe book with serving sizes and shopping lists

## First meal

Open the web interface through the HTTPS address supplied by Umbrel. Choose Breakfast, open Easy Pancakes and adjust the servings. Add the recipe to Shopping List to see the quantities by aisle. In the editor, `@flour{125%g}` marks an ingredient. Wait for changes to save before closing the tab.

## Access and files

This is one shared cookbook. Umbrel login protects the interface. Anyone you authorize through Umbrel can change its contents. Do not expose it directly. The configured browser origin uses the Umbrel device domain, not an arbitrary proxy alias.

The upstream sample collection is copied only into an empty library at first setup. Your recipes and images live in `data/library/book`, and configuration in `data/config`. Stop the app before copying both directories to private backup storage. Restore both together, preserving ownership and the library folder, before starting again. Keep a separate copy before removing the app.
