#!/bin/bash
# Start a box from any shell: picks the venv, reads the class broker
# password from the Lab 6 station file, and on the Pi frees the PiTFT buttons.
#
#   ./run.sh --name a                  # on the Pi
#   ./run.sh --name b --button key     # on a laptop
cd "$(dirname "$0")" || exit 1

if [ -f "$HOME/venv/bin/activate" ] && [ "$(uname -m)" = aarch64 ]; then
    . "$HOME/venv/bin/activate"                    # the Pi's venv from the labs
    sudo systemctl stop piscreen.service           # it holds the buttons; back on reboot
    wpctl set-volume @DEFAULT_AUDIO_SINK@ 100%     # box A's speaker was once found at 40%
else
    . .venv/bin/activate
fi

MQTT_PASSWORD="$(grep -o 'MQTT_PASSWORD", "[^"]*' '../../Lab 6/station/common.py' | cut -d'"' -f3)"
export MQTT_PASSWORD
exec python node.py "$@"
