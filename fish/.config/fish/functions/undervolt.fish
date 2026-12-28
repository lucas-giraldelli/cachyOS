# Curve Optimizer for the 5800X3D. Values are always negative:
#   undervolt              show offsets and Tccd1
#   undervolt 15           all cores at -15, live until reboot
#   undervolt 15 0=10      all at -15, core 0 at -10
#   undervolt reset        back to 0
#   ... --save             also write it to ryzen-undervolt.service (boot value)
#   ... --boot             only the boot value, nothing changes until the reboot
function undervolt --description '5800X3D Curve Optimizer (always negative)'
    python3 ~/projects/cachyOS/scripts/undervolt.py $argv
end
