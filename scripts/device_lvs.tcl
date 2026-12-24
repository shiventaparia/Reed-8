set a [readnet spice layout.spice]
set b [readnet spice source.spice]
lvs "$a reed8_die" "$b reed8_die" [file join [file dirname [info script]] io_flatten.tcl] $::env(REPORT) -json
quit
