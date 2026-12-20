YOSYS ?= yosys
IVERILOG ?= iverilog
.PHONY: all test synth gates vectors
all: demo test gates exhaustive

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
