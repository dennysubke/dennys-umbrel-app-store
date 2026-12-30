import subprocess,time

def check(lines):
    return any('--type=renderer' in line and '--no-sandbox' not in line for line in lines) and not any('--no-sandbox' in line and '--type=renderer' in line for line in lines)

if __name__=='__main__':
    deadline=time.monotonic()+80
    seen=0
    while time.monotonic()<deadline:
        out=subprocess.check_output(['docker','top','display','-eo','pid,args'],text=True)
        seen=seen+1 if check(out.splitlines()) else 0
        if seen>=4:break
        time.sleep(2)
    print('stable renderer',seen>=4)
    sys_exit=0 if seen>=4 else 1
    raise SystemExit(sys_exit)
