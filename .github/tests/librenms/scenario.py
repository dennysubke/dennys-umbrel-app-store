import sys
text=sys.stdin.read()
print(text[:480])
assert '127.0.0.1 is alive' in text.splitlines(), 'Required LibreNMS IPv4 check did not pass'
