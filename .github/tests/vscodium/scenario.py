import sys

def issue(line):
    for key in ('No usable sandbox','Failed to move to new namespace','Running as root without','zygote_host_impl_linux','Operation not permitted','sandbox helper binary','SUID sandbox helper','namespace_sandbox','Failed to connect to Wayland','Missing X server'):
        if key.lower() in line.lower():return key
    return ''

if __name__=='__main__':
    print(sorted(set(filter(None,map(issue,sys.stdin)))))
