# The official Prowlarr app does not export its own API key. Resolve its
# current data root, including external storage, without mounting its database.
_kinopeer_root=$(printf '%s' "${SCRIPT_APP_DATA_ROOTS:-}" | jq -r '.prowlarr // empty' 2>/dev/null || true)
_kinopeer_xml="${_kinopeer_root:-${UMBREL_ROOT}/app-data/prowlarr/data}/config/config.xml"
APP_DENNY_KINOPEER_PROWLARR_KEY=""
if [[ -f "$_kinopeer_xml" && ! -L "$_kinopeer_xml" ]]; then
  APP_DENNY_KINOPEER_PROWLARR_KEY=$(sed -nE 's|^[[:space:]]*<ApiKey>([[:xdigit:]]{32})</ApiKey>[[:space:]]*$|\1|p' "$_kinopeer_xml" 2>/dev/null || true)
  if [[ ! "$APP_DENNY_KINOPEER_PROWLARR_KEY" =~ ^[[:xdigit:]]{32}$ ]]; then
    APP_DENNY_KINOPEER_PROWLARR_KEY=""
  fi
fi
# If Prowlarr hasn't created its config yet, the app offers manual entry.
export APP_DENNY_KINOPEER_PROWLARR_KEY
unset _kinopeer_root _kinopeer_xml
