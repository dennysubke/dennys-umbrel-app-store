# SmokePing on Umbrel

A latency monitor for tracking response times and packet loss

## First measurements

Sign in through Umbrel. Open Local services and choose a target. The built-in Curl probe measures HTTP request time from inside the container, not the browser. The starting targets are the local web server and two static assets. Allow several intervals for the charts to fill. Loss here means failed samples, not necessarily ICMP packet loss.

## Configure a target

Stop the app. In data/config/Targets add a stanza under Local and restart. Use only destinations you control. A host must be reachable from the container. Never include credentials in a target URL. Example for a service on your own LAN (replace the address):

```text
++ Status
menu = Status page
title = Service status
host = 192.0.2.1
urlformat = http://%host%/status
```

Keep the original probe, step and sample count for existing history. New checks generate repeated traffic. This configuration does not require privileged probes. The dashboard shares the same targets with everyone who has access. Back up data/config and data/history together while stopped. Restore with original ownership.
