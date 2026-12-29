import path from 'node:path';

const theme = path.join(process.cwd(), 'node_modules', '@raneto/theme-default');
const { SESSION_SECRET, EDITOR_PASSWORD } = process.env;
if (!SESSION_SECRET || !EDITOR_PASSWORD) throw new Error('Umbrel credentials missing');

export default {
  site_title: 'Raneto Docs', base_url: '', path_prefix: '', nowrap: true,
  support_email: '', copyright: '', excerpt_length: 400,
  page_sort_meta: 'sort', category_sort: true,
  show_on_home_default: true, show_on_menu_default: true,
  theme_dir: theme, theme_name: 'dist', public_dir: path.join(theme, 'dist', 'public'),
  content_dir: '/config/content/pages', image_url: '/images', analytics: '',
  allow_editing: true, authentication: true, authentication_for_edit: true,
  authentication_for_read: false, googleoauth: false,
  google_group_restriction: { enabled: false }, oauth2: {},
  secret: SESSION_SECRET, credentials: [{ username: 'editor', password: EDITOR_PASSWORD }],
  locale: 'en', searchExtraLanguages: [], datetime_format: 'Do MMM YYYY',
  rtl_layout: false, home_meta: {}, table_of_contents: false,
  table_of_contents_options: {}, menu_on_pages: true, menu_on_page_collapsible: true,
};
