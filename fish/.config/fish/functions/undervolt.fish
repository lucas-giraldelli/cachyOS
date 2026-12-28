# Curve Optimizer for the 5800X3D, live until reboot. Values are always negative:
#   undervolt              show offsets and Tccd1
#   undervolt 15           all cores at -15
#   undervolt 15 0=10      all at -15, core 0 at -10
#   undervolt reset        back to 0
# The boot value is in /etc/systemd/system/ryzen-undervolt.service.
function undervolt --description '5800X3D Curve Optimizer (always negative)'
    python3 ~/projects/cachyOS/scripts/undervolt.py $argv
end
