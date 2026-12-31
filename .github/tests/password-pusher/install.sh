set -euo pipefail
mkdir shots
fixture="$PWD"
trap 'docker rm -fv lab; docker network rm studio >/dev/null || true' EXIT
pull_checked(){
  local message delay
  for delay in 5 15 35 0;do
    if message=$(docker pull -q "$1" 2>&1);then return 0;fi
    if ! grep -Eiq 'toomanyrequests|429|timeout|connection reset|unexpected EOF' <<<"$message" || [[ $delay == 0 ]];then echo "Pull failed: $1";return 1;fi
    sleep "$delay"
  done
}
pull_checked pglombardo/pwpush:2.21.0@sha256:e20b99e5682bb9937fb1a3211942c7ad73f467ae0ac16ac3e44f18e654ab3e62
docker network create --internal studio
export PWPUSH_MASTER_KEY=$(openssl rand -hex 32) SECRET_KEY_BASE=$(openssl rand -hex 64)
docker run -d --name lab --network studio --cap-drop ALL --user 1000:1000 --security-opt no-new-privileges --log-driver none -e PWPUSH_MASTER_KEY -e SECRET_KEY_BASE -e PWP__ALLOW_ANONYMOUS=false -e PWP__DISABLE_SIGNUPS=true -e PWP__CHECK_FOR_UPDATES=false -e PWP__SECURE_COOKIES=true -e PWP__ENABLE_USER_ACCOUNT_EMAILS=false -e RAILS_LOG_TO_STDOUT=true -e PORT=5100 --entrypoint /bin/sh pglombardo/pwpush:2.21.0@sha256:e20b99e5682bb9937fb1a3211942c7ad73f467ae0ac16ac3e44f18e654ab3e62 -ec 'exec /usr/local/bin/docker-entrypoint >/dev/null 2>&1'
ip=$(docker inspect -f '{{.NetworkSettings.Networks.studio.IPAddress}}' lab)
for n in {1..150}; do
  curl -fs "http://$ip:5100/up" -o /dev/null && break
  test "$(docker inspect -f '{{.State.Running}}' lab)" = true || break
  sleep 1
done
curl -fs "http://$ip:5100/up" -o /dev/null || { docker inspect -f '{{.State.Status}} {{.State.ExitCode}}' lab;exit 1; }
umask 077
if ! command -v certutil >/dev/null;then sudo apt-get install -y libnss3-tools;fi
mkdir -p "$HOME/.pki/nssdb"
if [[ ! -f "$HOME/.pki/nssdb/cert9.db" ]];then certutil -N -d "sql:$HOME/.pki/nssdb" --empty-password;fi
mkdir -p "$fixture/certs"
openssl req -x509 -nodes -newkey rsa:2048 -keyout "$fixture/issuer.key" -out "$fixture/issuer.crt" -days 1 -subj '/CN=Disposable Studio Test CA' -addext 'basicConstraints=critical,CA:TRUE' -addext 'keyUsage=critical,keyCertSign,cRLSign' 2>/dev/null
openssl req -nodes -newkey rsa:2048 -keyout "$fixture/certs/studio.key" -out "$fixture/leaf.csr" -subj '/CN=localhost' 2>/dev/null
printf 'subjectAltName=DNS:localhost\nbasicConstraints=critical,CA:FALSE\nextendedKeyUsage=serverAuth\n' > "$fixture/leaf.ext"
openssl x509 -req -in "$fixture/leaf.csr" -CA "$fixture/issuer.crt" -CAkey "$fixture/issuer.key" -CAcreateserial -out "$fixture/certs/studio.cert" -days 1 -extfile "$fixture/leaf.ext"
openssl verify -verify_hostname localhost -CAfile "$fixture/issuer.crt" "$fixture/certs/studio.cert"
certutil -A -d "sql:$HOME/.pki/nssdb" -t 'C,,' -n studio-ci -i "$fixture/issuer.crt"
python3 .github/tests/password-pusher/browser.py https://localhost:8080 fresh "$ip"
