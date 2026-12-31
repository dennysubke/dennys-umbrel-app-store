# Sourced by umbrelOS with Bash. Inspect host state without changing it.
export APP_DARM_ACCESS=none APP_DARM_GROUP=none APP_DARM_STATUS=no-sr-devices
export APP_DARM_SR=none APP_DARM_INODE=none APP_DARM_SR2=none APP_DARM_INODE2=none

_darm_select() {
    local sys=/sys dev=/dev run=/run/udev/data
    local node sr target seq gid record result status=""
    local names=() inodes=()
    gid=$(getent group cdrom | cut -d: -f3) || gid=""
    for node in "$sys"/class/block/sr[0-9]*; do
        sr=${node##*/}
        [[ $sr =~ ^sr([0-9]|1[0-9]|20)$ ]] || continue
        record="$run/b11:${sr#sr}"
        # Reject each ineligible device separately, before counting usable drives.
        if [[ ! -b $dev/$sr || -L $dev/$sr ]]; then
            result=no-block-device
        elif [[ $(<"$node/device/type") != 5 || $(<"$node/dev") != "11:${sr#sr}" ||
                $(stat -c '%t:%T' "$dev/$sr") != "$(printf 'b:%x' "${sr#sr}")" ]]; then
            result=not-optical
        elif ! target=$(readlink -e "$node/device") || [[ ! $target =~ /(usb|ata)[0-9]+/ ]]; then
            result=unsupported-bus
        elif ! seq=$(stat -Lc %i "$node/device") || [[ ! $seq =~ ^[1-9][0-9]*$ ]]; then
            result=no-device-id
        elif [[ ! $gid =~ ^[1-9][0-9]*$ || $(stat -c %g "$dev/$sr") != "$gid" ]]; then
            result=not-cdrom-group
        elif [[ ! -f $record || -L $record ]] || ! grep -qx 'E:ID_CDROM=1' "$record"; then
            result=no-udev-cdrom
        else
            names+=("$sr")
            inodes+=("$seq")
            if [[ $target =~ /usb[0-9]+/ ]]; then result=usb; else result=ata; fi
        fi
        status+="${status:+ }$sr=$result"
    done
    export APP_DARM_STATUS="${status:-no-sr-devices}"
    case ${#names[@]} in
        0) return 0 ;;
        1) export APP_DARM_ACCESS=optical ;;
        2) export APP_DARM_ACCESS=pair APP_DARM_SR2="${names[1]}" APP_DARM_INODE2="${inodes[1]}" ;;
        *) export APP_DARM_STATUS="too-many-drives $status"; return 0 ;;
    esac
    export APP_DARM_SR="${names[0]}" APP_DARM_INODE="${inodes[0]}" APP_DARM_GROUP="$gid"
}
_darm_select 2>/dev/null || :
unset -f _darm_select
