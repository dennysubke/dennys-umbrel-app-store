# A new checkout, script revision or CPU architecture gets its own cache.
key=$(cd /package && sha256sum install.sh catalog.cjs integrate.mjs pnpm-lock.yaml | sha256sum | cut -c1-16)
target="/runtime/workout-$(uname -m)-$key"
