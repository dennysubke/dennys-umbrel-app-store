// Applied to xitanggg/open-resume 4f8255a during the offline export.
import { readFileSync, writeFileSync, copyFileSync } from 'node:fs'

function edit(path, before, after) {
  const text = readFileSync(path, 'utf8')
  const result = text.replace(before, () => after)
  if (text === result) throw new Error('Unexpected upstream source in ' + path)
  writeFileSync(path, result)
}

edit('next.config.js', "output: 'standalone',", [
  "output: 'export',",
  "  images: { unoptimized: true },",
  "  experimental: { cpus: 2 },",
].join('\n'))
edit('src/app/layout.tsx', /import \{ Analytics \}.*\n/, '')
edit('src/app/layout.tsx', / *<Analytics \/>\n/, '')
edit('src/app/components/TopNavBar.tsx', /<div className="ml-1 mt-1">[\s\S]*?<\/div>/,
  '<a download className="px-1.5 py-2 text-gray-500 hover:underline lg:px-4" href="/source.tar.gz">Source</a>')

// Keep text from imported PDFs as literal text in the editable bullet list.
edit('src/app/components/ResumeForm/Form/InputGroup.tsx', 'return bulletListStrings.map((text) =>',
  'return bulletListStrings.map((s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")).map((text) =>')
edit('src/app/components/Resume/ResumeControlBar.tsx', 'download={fileName}', 'download={fileName + ".pdf"}')

// The original PDF.js package remains a build-time type dependency only.
copyFileSync('packaging/read-pdf.ts.in', 'src/app/lib/parse-resume-from-pdf/read-pdf.ts')
const drop = 'src/app/components/ResumeDropzone.tsx'
edit(drop, 'const hasFile = Boolean(file.name);', [
  'const [error, setError] = useState(false);',
  '  const [busy, setBusy] = useState(false);',
  '  const hasFile = Boolean(file.name);'
].join('\n'))
edit(drop, 'const newFile = files[0];', 'const newFile = files[0];\n    if (!newFile) return;')
edit(drop, 'setFile(defaultFileState);', 'setError(false);\n    setFile(defaultFileState);')
edit(drop, 'const resume = await parseResumeFromPdf(file.fileUrl);', [
  'setBusy(true);',
  '    setError(false);',
  '    const resume = await parseResumeFromPdf(file.fileUrl).catch(() => null);',
  '    setBusy(false);',
  '    if (!resume) { setError(true); return; }',
].join('\n'))
edit(drop, 'onClick={onRemove}', 'disabled={busy} onClick={onRemove}')
edit(drop, 'onClick={onImportClick}', 'disabled={busy} onClick={onImportClick}')
edit(drop, 'Note: {!playgroundView', '{error && <span role="alert" className="block text-red-600">Could not read this PDF. Choose an unlocked PDF with selectable text.</span>}\n                Note: {!playgroundView')

const parser = 'src/app/resume-parser/page.tsx'
edit(parser, /  useEffect\(\(\) => \{[\s\S]*?\}, \[fileUrl\]\);/, [
  '  const [error, setError] = useState(false);',
  '  useEffect(() => {',
  '    let active = true;',
  '    setTextItems([]);',
  '    setError(false);',
  '    readPdf(fileUrl).then(items => { if (active) setTextItems(items); })',
  '      .catch(() => { if (active) setError(true); });',
  '    return () => { active = false; };',
  '  }, [fileUrl]);'
].join('\n'))
edit(parser, '<ResumeTable resume={resume} />',
  '{error ? <p role="alert">Could not read this PDF. Choose an unlocked PDF with selectable text.</p> : <ResumeTable resume={resume} />}')
edit(parser, /"resume-example\//g, '"/resume-example/')
