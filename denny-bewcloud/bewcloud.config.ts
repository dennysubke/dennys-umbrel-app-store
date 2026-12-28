export default {
  auth: {
    baseUrl: Deno.env.get('PUBLIC_URL'),
    allowSignups: false,
    enableEmailVerification: false,
    enableForeverSignup: true,
  },
  core: { enabledApps: ['dashboard', 'files', 'photos', 'notes', 'news', 'expenses'] },
  files: { allowPublicSharing: false },
};
