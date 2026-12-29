#!/bin/sh
set -eu
umask 077
printf 'server:%s\ngateway:%s\n' "$MQTT_PASSWORD" "$GATEWAY_PASSWORD" > /tmp/accounts
mosquitto_passwd -U /tmp/accounts
unset MQTT_PASSWORD GATEWAY_PASSWORD
exec mosquitto -c /config/broker.conf
