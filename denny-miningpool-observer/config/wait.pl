use strict;
use warnings;
use IO::Socket::INET;
use IO::Select;
$SIG{PIPE} = 'IGNORE';
$ENV{PGCONNECT_TIMEOUT} = 3;
my $supported = $ENV{NETWORK_NAME} =~ /\A(?:mainnet|regtest)\z/;
my $message = $supported
    ? 'Waiting for Bitcoin Node to finish syncing and for the observer to load its reference lists. Check your node and internet connection if this page persists.'
    : 'Switch your Bitcoin node to mainnet, then restart Miningpool Observer. The pool and address lists cover Bitcoin mainnet.';
my $body = qq{<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="refresh" content="10"><title>Miningpool Observer</title>
<style>body{background:#f8f9fa;color:#17212a;font:17px/1.6 system-ui;margin:12vh auto;max-width:34rem;padding:2rem}h1{line-height:1.15}small{color:#586676}</style>
<h1>Miningpool Observer</h1><p>$message</p><small>This page refreshes automatically every 10 seconds.</small></html>};
my $listener = IO::Socket::INET->new(LocalPort=>8080, Listen=>8, ReuseAddr=>1) or die $!;
my $io = IO::Select->new($listener);
my $next_check = 0;
while (1) {
    if ($supported && time >= $next_check) {
        $next_check = time + 5;
        # Only run a static query, without any data from HTTP requests.
        my $schema = qx{psql -XAtq -h db -U dashboard -d observations -c "SELECT to_regclass('public.node_info') IS NOT NULL" 2>/dev/null};
        if ($schema =~ /^t$/) {
            my $ready = qx{psql -XAtq -h db -U dashboard -d observations -c "SELECT 1 FROM node_info WHERE version <> '-'" 2>/dev/null};
            last if $ready =~ /^1$/;
        }
    }
    next unless $io->can_read(1);
    my $client = $listener->accept() or next;
    if (IO::Select->new($client)->can_read(1)) {
        sysread($client, my $buffer, 8192);
        print $client "HTTP/1.1 200 OK\r\nCache-Control: no-store\r\nContent-Type: text/html; charset=utf-8\r\nConnection: close\r\nContent-Length: ",length($body),"\r\n\r\n",$body;
    }
    close $client;
}
