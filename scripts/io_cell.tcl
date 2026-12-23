# Minimal reproducer. Run in a fresh directory with the SG13G2 Magic rcfile.
drc off
crashbackups disable
locking disable
gds read $::env(PDK_DIR)/libs.ref/sg13g2_io/gds/sg13g2_io.gds
load sg13g2_IOPadIn
extract do local
extract no capacitance
extract no coupling
extract no resistance
extract no adjust
extract unique notopports
extract all
ext2spice lvs
ext2spice -o input.spice sg13g2_IOPadIn.ext
quit -noprompt
