# Loaded by Bash only for armbian-hardware-optimize.service.
# ALSA restore and UCM own RK809. The generic batch writes DAC=255 twice
# and selects an Orange Pi headphone path even with no headphones.
if [[ $0 == /usr/lib/armbian/armbian-hardware-optimization ]]; then
    amixer() {
        if [[ ${BASH_SOURCE[1]-} == /usr/lib/armbian/armbian-audio-config &&
              $# == 3 && $1 == -c && $2 == rockchiprk809 && $3 == --stdin &&
              -e /proc/asound/rockchiprk809 ]]; then
            cat >/dev/null
            echo "K11C: preserving RK809 ALSA state and UCM routing" >&2
            return 0
        fi
        command amixer "$@"
    }
fi
