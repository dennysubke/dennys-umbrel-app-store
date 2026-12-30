# Sourced by umbrelOS with Bash. No writes or host changes.
export APP_DARM_ACCESS=none APP_DARM_SR=none APP_DARM_INODE=none APP_DARM_GROUP=none
_darm_select() {
    local sys=/sys dev=/dev run=/run/udev/data
    local candidates=("$sys"/class/block/sr[0-9]*) node sr target gid record seq
    [[ ${#candidates[@]} == 1 ]] || return 1
    node=${candidates[0]}
    sr=${node##*/}
    [[ $sr =~ ^sr([0-9]|1[0-9]|20)$ && -b $dev/$sr && ! -L $dev/$sr ]] || return 1
    [[ $(<"$node/device/type") == 5 ]] || return 1
    target=$(readlink -e "$node/device") || return 1
    [[ $target =~ /usb[0-9]+/ ]] || return 1
    [[ $(<"$node/dev") == "11:${sr#sr}" ]] || return 1
    [[ $(stat -c '%t:%T' "$dev/$sr") == "$(printf 'b:%x' "${sr#sr}")" ]] || return 1
    seq=$(stat -Lc %i "$node/device") || return 1
    [[ $seq =~ ^[1-9][0-9]*$ ]] || return 1
    gid=$(stat -c %g "$dev/$sr") || return 1
    [[ $gid =~ ^[1-9][0-9]*$ && $gid == "$(getent group cdrom | cut -d: -f3)" ]] || return 1
    record="$run/b11:${sr#sr}"
    [[ -f $record && ! -L $record ]] && grep -qx 'E:ID_CDROM=1' "$record" || return 1
    export APP_DARM_SR="$sr" APP_DARM_INODE="$seq" APP_DARM_GROUP="$gid" APP_DARM_ACCESS=optical
}
_darm_select 2>/dev/null || :
unset -f _darm_select
