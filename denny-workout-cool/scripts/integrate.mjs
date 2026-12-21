import { readFileSync, writeFileSync } from 'node:fs';

// Each edit must match the pinned upstream tree. Fail closed on version drift.
function edit(path, ...changes) {
  let text = readFileSync(path, 'utf8');
  for (const [pattern, replacement] of changes) {
    const next = text.replace(pattern, replacement);
    if (text === next) throw new Error('Unmatched integration in ' + path + ': ' + pattern);
    text = next;
  }
  writeFileSync(path, text);
}

// Umbrel supplies one trusted HTTPS origin. Use Better Auth's own password
// storage for new local accounts and keep password changes on the same path.
edit('src/features/auth/lib/better-auth.ts',
  [/import \{ UserRole \}.*\n/, ''],
  [/import \{ hashStringWithSalt \}.*\n/, ''],
  [/  \/\/ trustedOrigins:.*\n  trustedOrigins: .*/, '  trustedOrigins: [env.BETTER_AUTH_URL],'],
  [/      console.log\(".*customSession.*\n/, ''],
  [/      role: \{\s*type: "string",\s*\},/, ''],
  [/    password: \{[\s\S]*?\n    enabled: true,/, '    enabled: true,'],
  [/  socialProviders: \{[\s\S]*?\n  \},\n\}\);/, '});']);
edit('src/features/update-password/model/update-password.action.ts',
  [/import \{ hashStringWithSalt \}.*\nimport \{ env \}.*\n/, 'import { hashPassword, verifyPassword } from "better-auth/crypto";\n'],
  [/  const hashedCurrentPassword[^]*?if \(hashedCurrentPassword !== password\)/, '  if (!password || !(await verifyPassword({ hash: password, password: currentPassword })))'],
  ['hashStringWithSalt(newPassword, env.BETTER_AUTH_SECRET)', 'await hashPassword(newPassword)']);
edit('src/features/auth/signup/model/signup.action.ts',
  [/import \{ UserRole \}.*\n/, ''], [/        role: UserRole.user,\n/, '']);
edit('src/env.ts', [/    GOOGLE_CLIENT_.*\n/g, '']);
edit('src/features/auth/signin/ui/CredentialsLoginForm.tsx',
  [/import \{ ProviderButton \}.*\n/, ''],
  [/      <div className="relative">\s*<div className="absolute inset-0 flex items-center">[^]*?<ProviderButton .*?\/>/, '']);
edit('src/features/auth/signup/ui/signup-form.tsx',
  [/import \{ ProviderButton \}.*\n/, ''],
  [/        <div className="relative">\s*<div className="absolute inset-0 flex items-center">[^]*?<ProviderButton .*?\/>\s*<\/div>/, '      </Form>']);
edit('src/shared/lib/premium/premium.manager.ts', ['    stripe: new StripeProvider(),', '    ...(process.env.STRIPE_SECRET_KEY ? { stripe: new StripeProvider() } : {}),']);
edit('src/shared/lib/analytics/server.ts', ['  const cookiesStore = await cookies();',
  '  if (!env.NEXT_PUBLIC_OPENPANEL_CLIENT_ID) return { track: (_event: {event: string} & TrackProperties) => {} };\n  const cookiesStore = await cookies();']);
edit('src/shared/lib/server-url.ts', ['return "http://localhost:3000";', 'return process.env.BETTER_AUTH_URL || "http://localhost:3000";']);
edit('app/[locale]/layout.tsx', [/ +<link as="style" href="https:\/\/fonts.googleapis.com.*\n/, '']);

// The public catalog contains text, not video licenses. Let both the
// builder and the active session open written instructions without a URL.
const ui = 'src/features/workout-builder/ui/';
for (const name of ['exercise-list-item', 'exercise-card']) {
  edit(ui + name + '.tsx',
    ['{exercise.fullVideoUrl && <ExerciseVideoModal', '{(exercise.description || exercise.fullVideoUrl) && <ExerciseVideoModal'],
    [/\bPlay\b/g, 'BookOpen'],
    [name === 'exercise-card' ? 'workout_builder.exercise.watch_video' : 'object-cover scale-[1.5]',
      name === 'exercise-card' ? 'workout_builder.session.see_instructions' : 'object-contain']);
}
edit('src/features/workout-session/ui/workout-session-sets.tsx',
  ['details && details.fullVideoUrl && videoModal.open', 'details && (details.description || details.fullVideoUrl) && videoModal.open'],
  ['object-cover scale-[1.35]', 'object-contain'], [/\bPlay\b/g, 'BookOpen']);
edit(ui + 'exercise-video-modal.tsx',
  [/\bPlay\b/g, 'BookOpen'],
  ['t("statistics.tabs.video")', 't("workout_builder.session.see_instructions")'],
  ['<div className="w-full aspect-video bg-black flex items-center justify-center">', '{videoUrl && <div className="w-full aspect-video bg-black flex items-center justify-center">'],
  [/            <\/div>\n\n            \{\/\* Instructions/, '            </div>}\n\n            {/* Instructions'],
  ['dangerouslySetInnerHTML={{ __html: introduction }}', 'children={introduction}'],
  ['dangerouslySetInnerHTML={{ __html: description }}', 'style={{ whiteSpace: "pre-line" }} children={description}']);

// Bound memory use on both native runner sizes.
edit('next.config.ts', ['  reactStrictMode: true,', '  reactStrictMode: true,\n  experimental: { cpus: 2 },']);
edit('app/api/auth/signup/route.ts', [/import \{ UserRole \}.*\n/, ''], [/        role: UserRole.user,\n/, '']);
edit('app/[locale]/layout.tsx',
  [/import \{ Inter, Permanent_Marker \}.*\n/, 'import localFont from "next/font/local";\n'],
  [/const inter = Inter\(\{[^]*?const permanentMarker = Permanent_Marker\(\{[^]*?\}\);/,
   'const permanentMarker = localFont({src: "./marker.woff2", variable: "--font-permanent-marker", display: "swap"});'],
  [/ +inter.variable,\n/, '']);
edit('src/shared/styles/globals.css',
  [/^@import url\("https:\/\/fonts.googleapis.com.*\n/, ''],
  ['"Plus Jakarta Sans", sans-serif', 'var(--font-geist-sans), sans-serif']);
edit('proxy.ts', [/, request.url\)/g, ', process.env.BETTER_AUTH_URL || request.url)']);
edit('package.json', ['"next": "16.2.1"', '"next": "16.2.12"'],
  ['"react": "^19.2.1"', '"react": "19.2.9"'],
  ['"react-dom": "^19.2.1"', '"react-dom": "19.2.9"']);
