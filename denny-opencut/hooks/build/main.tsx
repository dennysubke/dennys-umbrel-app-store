import { createRoot } from "react-dom/client"
import { ThemeProvider } from "next-themes"
import { TooltipProvider } from "@/components/ui/tooltip"
import { Toaster } from "@/components/ui/sonner"
import Projects from "@/app/projects/page"
import Editor from "@/app/editor/[project_id]/page"
import "@/app/globals.css"
import "./inter.css"

const root = createRoot(document.getElementById("root")!)
if (!window.isSecureContext || !navigator.storage?.getDirectory) {
  root.render(<main className="p-8">Open OpenCut over HTTPS in a desktop browser with local file storage enabled. Trust your Umbrel LAN certificate first.</main>)
} else {
  root.render(
    <ThemeProvider attribute="class" defaultTheme="dark" disableTransitionOnChange>
      <TooltipProvider>
        <Toaster />
        {/^\/editor\/[^/]+\/?$/.test(location.pathname) ? <Editor /> : <Projects />}
      </TooltipProvider>
    </ThemeProvider>
  )
}
