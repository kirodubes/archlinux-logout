# Kiro: no notifications on top of the lock screen; lock_on_top.py says why they were there.
# betterlockscreen SOURCES this at every start through /etc/betterlockscreenrc: no set -e, no exit.
# Its own step before the lock (prelock) is kept, ours comes after it.
if declare -F prelock >/dev/null && ! declare -F _bls_prelock >/dev/null; then
    eval "_bls_$(declare -f prelock)"
    prelock() {
        _bls_prelock "$@"
        python3 /usr/share/archlinux-logout/lock_on_top.py >/dev/null 2>&1 &
    }
fi
