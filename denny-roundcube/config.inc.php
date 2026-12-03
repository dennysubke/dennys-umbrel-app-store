<?php

// Accept only a fixed mail endpoint supplied by the Umbrel owner.
$mailEndpoint = static function (string $setting, string $defaultScheme): ?string {
    $value = trim((string) getenv($setting));
    if ($value === '') {
        return null;
    }

    $url = str_contains($value, '://') ? $value : $defaultScheme . '://' . $value;
    $parts = parse_url($url);
    if (!$parts || array_diff(array_keys($parts), ['scheme', 'host', 'port'])
        || !in_array($parts['scheme'] ?? '', ['ssl', 'tls'], true)
        || empty($parts['host']) || ($parts['port'] ?? 1) < 1) {
        return null;
    }

    $host = $parts['host'];
    $ipv6 = str_starts_with($host, '[') && str_ends_with($host, ']')
        && filter_var(substr($host, 1, -1), FILTER_VALIDATE_IP, FILTER_FLAG_IPV6);
    if (!$ipv6 && !filter_var($host, FILTER_VALIDATE_DOMAIN, FILTER_FLAG_HOSTNAME)) {
        return null;
    }

    return $parts['scheme'] . '://' . strtolower($host)
        . (isset($parts['port']) ? ':' . $parts['port'] : '');
};

$imap = $mailEndpoint('IMAP_SERVER', 'ssl');
$smtp = $mailEndpoint('SMTP_SERVER', 'tls');
$config['imap_host'] = $imap ?? [];
$config['smtp_host'] = $smtp ?? [];
if (PHP_SAPI !== 'cli' && (!$imap || !$smtp)) {
    $config['plugins'][] = 'umbrel_setup';
}

$config['use_https'] = true;
$config['proxy_whitelist'] = array_filter([(string) getenv('UMBREL_GATEWAY_IP')]);
$config['session_samesite'] = 'Lax';

// A change of provider requires a fresh login before credentials can be reused.
$endpoints = $imap . "\n" . $smtp;
$cookie = 'denny_roundcube_' . substr(hash('sha256', $endpoints), 0, 16);
$config['session_name'] = $cookie . '_id';
$config['session_auth_name'] = $cookie . '_auth';
$config['cipher_method'] = 'AES-256-GCM';
$config['des_key'] = hash_hmac('sha256', $endpoints, $config['des_key'], true);

$tls = ['verify_peer' => true, 'verify_peer_name' => true];
if (is_file('/var/roundcube/trust/mail-ca.pem')) {
    $tls['cafile'] = '/var/roundcube/trust/mail-ca.pem';
}
$config['imap_conn_options'] = ['ssl' => $tls];
$config['smtp_conn_options'] = ['ssl' => $tls];
