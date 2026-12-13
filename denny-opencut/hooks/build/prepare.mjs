import { readFileSync, writeFileSync } from "node:fs"

// Adapt only the two client routes. Keep the upstream editor, renderer and storage.
function edit(path, changes) {
  const file = "src/" + path
  let source = readFileSync(file, "utf8").replaceAll("\r\n", "\n")
  for (const [pattern, replacement] of changes) {
    const next = source.replace(pattern, replacement)
    if (source === next) throw new Error(`OpenCut source changed in ${file}: ${pattern}`)
    source = next
  }
  writeFileSync(file, source)
}

const noNews = [/^.*ChangelogNotification.*\n/gm, ""]
edit("app/projects/page.tsx", [
  noNews,
  [/\bHome\b/, "OpenCut"],
  ["<ProjectsHeader />", `<ProjectsHeader />
      <p className="px-8 pt-2 text-sm text-muted-foreground">
        Projects and media stay in this browser on this device. Keep your originals and export finished videos before clearing site data.
      </p>`],
])
edit("app/editor/[project_id]/page.tsx", [
  noNews,
  [/^.*Onboarding.*\n/gm, ""],
])
edit("components/editor/editor-header.tsx", [[/^.*FeedbackPopover.*\n/gm, ""]])
edit("components/editor/mobile-gate.tsx", [['href="/roadmap"', 'href="https://opencut.app/roadmap"']])

// Hide upstream placeholders and the search tab that needs a Freesound API key.
// Local audio imports use the standard media panel.
edit("components/editor/panels/assets/tabbar.tsx", [
  ["TAB_KEYS.map", 'TAB_KEYS.filter(key => !["sounds", "transitions", "adjustment"].includes(key)).map'],
])
edit("components/editor/panels/assets/index.tsx", [
  [/^import .*SoundsView.*\n/m, ""],
  ["sounds: <SoundsView />", "sounds: <MediaView />"],
])
edit("components/editor/panels/assets/draggable-item.tsx", [
  ["name.length > 8", "name.length > 19"],
  ['onClick={(e) => {', 'aria-label="Add to timeline" onClick={(e) => {'],
])
edit("fonts/google-fonts.ts", [
  ["if (fullLoaded.has(family))", 'if (family === "Inter" || fullLoaded.has(family))'],
])
