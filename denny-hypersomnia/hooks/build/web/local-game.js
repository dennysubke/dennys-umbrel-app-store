'use strict';
// LAN traffic goes directly to the host's published UDP port. The game must not
// use the public STUN/TURN services embedded in the official browser build.
const OriginalPeerConnection = window.RTCPeerConnection;
if (OriginalPeerConnection) {
  window.RTCPeerConnection = class extends OriginalPeerConnection {
    constructor(configuration, constraints) {
      super({...configuration, iceServers: []}, constraints);
    }
  };
}
const crazygames = false;
var Module = create_module(false);
Module.getUserGeolocation = function () {};
Module.arguments.push('--apply-config', '/local-config.json');
Module.preRun.push(function () {
  let nickname = '';
  try { nickname = new URLSearchParams(location.hash.slice(1)).get('nickname') || localStorage.getItem('hypersomnia-local-nickname') || ''; } catch (_) {}
  const config = {
    server_list_provider: location.origin + '/server_list',
    webrtc_signalling_server_url: (location.protocol === 'https:' ? 'wss://' : 'ws://') + location.host + '/signal',
    identity_broker_url: '',
    skip_tutorial: true,
    prompted_for_sign_in_once: true,
    last_seen_changelog_version: '4.5.0',
    dev_journal_seen_premiere_unix_utc: 1794589200,
    self_update: {update_on_launch: false},
    main_menu: {leaderboards_provider_url: ''},
    editor: {upload_url: ''},
    server: {external_arena_files_provider: ''}
  };
  if (nickname.trim()) config.client = {nickname: nickname.trim().slice(0, 20)};
  FS.writeFile('/local-config.json', JSON.stringify(config));
});
