<?php
// Loopback only. No account, external traffic or actual articles.
$server = stream_socket_server('tcp://127.0.0.1:21119');
if (!$server) {
    exit(1);
}
touch('/tmp/news-ready');
while ($client = @stream_socket_accept($server, 100)) {
    fwrite($client, "200 Local news server\r\n");
    stream_set_timeout($client, 10);
    while ($line = fgets($client)) {
        $command = trim($line);
        if ($command === 'QUIT') {
            fwrite($client, "205 Goodbye\r\n");
            break;
        }
        if (str_starts_with($command, 'GROUP ')) {
            $group = substr($command, 6);
            file_put_contents('/tmp/groups', $group.PHP_EOL, FILE_APPEND);
            fwrite($client, "211 0 1 0 $group\r\n");
        } elseif (str_starts_with($command, 'XOVER ') || str_starts_with($command, 'OVER ')) {
            fwrite($client, "224 No articles\r\n.\r\n");
        } else {
            fwrite($client, "500 Unknown command\r\n");
        }
    }
    fclose($client);
}
