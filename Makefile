YOSYS ?= yosys
IVERILOG ?= iverilog
.PHONY: all test synth gates vectors
all: demo test gates exhaustive pins host

.PHONY: tile
tile:
	python3 scripts/tile.py
	$(IVERILOG) $(IVFLAGS) -g2012 -s pins_tb -o build/tt_rtl build/ttihp27a/src/project.v tiny/pins_adapter.v build/tile_pins.v
	vvp build/tt_rtl
	$(YOSYS) -p 'read_verilog build/ttihp27a/src/project.v; synth -flatten -top tt_um_reed8_2074172; check -assert; write_verilog -noattr build/tt_gates.v' > build/tt_synth.log
	$(IVERILOG) $(IVFLAGS) -g2012 -s pins_tb -o build/tt_generic build/tt_gates.v tiny/pins_adapter.v build/tile_pins.v
	vvp build/tt_generic

.PHONY: host profile
host: vectors
	$(IVERILOG) $(IVFLAGS) -g2012 -s host_tb -o build/host rtl/reed8.v rtl/reed8_chip.v host/reed8_host.v tests/host_tb.sv
	vvp build/host
	$(YOSYS) -p 'read_verilog host/reed8_host.v; hierarchy -check -top reed8_host; proc; memory -nomap; check -assert; stat' > build/host_synth.log

profile:
	chipflow validate chip.toml --structure-only
	python3 scripts/profile_check.py

.PHONY: formal
formal:
	mkdir -p build
	$(YOSYS) -s formal/reed8.ys > build/formal.log
	grep 'SAT proof finished' build/formal.log

.PHONY: pins
pins: synth
	$(IVERILOG) $(IVFLAGS) -g2012 -s pins_tb -o build/pins_rtl rtl/reed8.v rtl/reed8_chip.v tests/pins_tb.v
	vvp build/pins_rtl
	$(YOSYS) -p 'read_verilog rtl/reed8.v rtl/reed8_chip.v; synth -flatten -top reed8_chip; check -assert; write_verilog -noattr build/chip_gates.v' > build/chip_synth.log
	$(IVERILOG) $(IVFLAGS) -g2012 -s pins_tb -o build/pins_gates build/chip_gates.v tests/pins_tb.v
	vvp build/pins_gates

vectors:
	mkdir -p build
	python3 reed.py examples/sum.asm > build/sum.hex
	python3 -m tests.vectors > build/model.log
	cat build/model.log

test: vectors
	$(IVERILOG) $(IVFLAGS) -g2012 -Wall -s check -o build/test rtl/reed8.v tests/check.sv
	vvp build/test

synth:
	mkdir -p build
	$(YOSYS) -s synth.ys > build/synth.log
	grep -E ' cells$$|Longest topological path' build/synth.log

gates: vectors synth
	$(IVERILOG) $(IVFLAGS) -g2012 -s check -o build/gate build/gates.v tests/check.sv
	vvp build/gate

.PHONY: exhaustive
exhaustive:
	mkdir -p build
	$(IVERILOG) $(IVFLAGS) -g2012 -s arithmetic -o build/arith rtl/reed8.v tests/arithmetic.sv
	vvp build/arith

INPUT ?= 5
.PHONY: demo
demo: vectors
	$(IVERILOG) $(IVFLAGS) -g2012 -s demo -o build/demo rtl/reed8.v tests/demo.sv
	vvp build/demo +input=$(INPUT) $(TRACE)
