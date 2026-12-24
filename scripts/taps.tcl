drc off
crashbackups disable
locking disable
set cell $::env(CELL)
gds read ../$cell.gds
load $cell
extract style ngspice(lvs)
extract do local
extract no capacitance
extract no coupling
extract no resistance
extract no adjust
extract unique notopports
extract all
ext2spice lvs
ext2spice -o taps.spice $cell.ext
quit -noprompt
