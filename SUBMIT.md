# Where to run and submit Reed-8

Checked 24 December 2026 in India. The [project is public](https://github.com/shiventaparia/Reed-8).
No shuttle account was created, project submitted or payment made.
Confirm current schedules, prices, eligibility and capacity with the operator.

## Run it now

With Python 3 installed, run these commands from this folder in PowerShell
or a terminal. The first program sums 1 to 5. The second doubles a byte and
shows overflow in the carry flag.

```text
python run_reed8.py --input 5
python run_reed8.py examples/double.asm --input 128 --trace
```

The first run writes 15 to FF in a program that takes 1,360 CPU clocks.
The second writes zero in 164 clocks with carry set. The runner uses the
original instruction model with zero-initialized RAM and a fixed input port.
Its instruction counts use the protocol lengths. It cannot measure physical
delay. For the bit-by-bit RTL, use [the local test flow](BUILD.md).
For a lab demonstration, use the [external FPGA host](BRINGUP.md)
and adapt the board constraints to your hardware. No fabrication slot is
needed for simulation or an FPGA prototype.

## Choose the fabrication route

### First priority for the Jane Street competition

Use **[EdgeWeave](EdgeWeave/COMPETITION.md)** as the team's protocol
emulator. It targets the specified 8×4 CMOS5L slot and includes the
assembler, programmable protocols, verification and a tested
[concurrent UART and SPI example](EdgeWeave/PARALLEL.md). Keep Reed-8
as a separate CPU project. The [two-chip example](bridge/README.md) is
optional extra evidence of what EdgeWeave's pins can do.

The [Jane Street announcement and FAQ](https://blog.janestreet.com/protocol-emulator-asic-competition/)
set a **January 18, 2027 deadline at 11:59 p.m. AoE**. That is
**January 19 at 5:29 p.m. IST**. One entry per team. Open source and
reprogrammability are required. Selection could cover fabrication and a
demo board. Selection is competitive. No award is assumed.

The [sign-up form](https://docs.google.com/forms/d/e/1FAIpQLSeF7fq756MegxZRQxotBwUJYZx-cL9MrGjxV0z4uD_J0sADxQ/viewform)
is for updates. The announcement says the **final submission form will
be added later**. Check that page and the team email before the deadline.
Jane Street lists [asic-competition@janestreet.com](mailto:asic-competition@janestreet.com)
for competition questions. Avoid confusing this with a separate paid
Tiny Tapeout reservation.

Keep the archived [build 15 package](https://github.com/shiventaparia/EdgeWeave/actions/runs/49983244782/artifacts/17090921847)
associated with its original revision and review the new source changes
before publishing. Reference the exact public contest revision, its license,
the build history, the replay command, the AI disclosure and zero setup
margin. Verify the current form's requested artifacts when available.

### Fabrication routes for the CPU

| Goal | Use | Starting point | What is still needed |
|---|---|---|---|
| Own SCL die in India | eChipHub / SCL C1D | [SCL configuration](chip.toml) and [pad plan](pads.toml) | Account assistance, eligible call, approved kit, physical build and review |
| Demonstrate the CPU on shared silicon | [Tiny Tapeout IHP27a](https://app.tinytapeout.com/shuttles/ttihp27a) | [Five project files](Reed-8-TTIHP27a-overlay.zip) | Official template, attribution, current workflow results, project and revision submission |
| Keep the full SG13G2 die | [IHP direct area request](https://dk.ihp-microelectronics.com/NewOpenSourceRequest.php?Run=915) | [Development layout](builds/die/reed8_die.gds) and [results](RESULTS.md) | Budget, acceptance, release naming, checks, packaging and approvals |

### SCL and eChipHub

[SCL directs users to eChipHub](https://www.scl.gov.in/pdk.html).
Try the [PDK access portal](https://verify.echiphub.in/) and the
[official help desk](https://echiphub.in/contact/) at
[support-edtech@nielit.ac.in](mailto:support-edtech@nielit.ac.in).
The [technical forum](https://community.echiphub.in/) also has an SCL
fabrication category. Use the [draft inquiry](SCL.md#target-and-access)
and include the failing page, time and a redacted screenshot. Keep OTPs,
passwords and private design data out of support posts.

The [government report on the first shuttle](https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2353332&lang=1&reg=3)
confirms submissions were received. I could not verify a subsequent
registration window for this 1.2 µm project. Ask about individual versus
institutional participation, the next design call, the assigned silicon
number, and the actual submission portal. The IHP GDS cannot be used here.

### Tiny Tapeout for shared silicon

The [published schedule](https://tinytapeout.com/chips/) lists TTIHP27a
closing **8 March 2027** with estimated shipment **23 August 2027**.
Check the [live run](https://app.tinytapeout.com/shuttles/ttihp27a) for
remaining tiles, the cutoff time and applicable terms. See the
[calculator](https://app.tinytapeout.com/calculator?pcbs=1&tiles=1) for a
one-tile and board estimate. A board and shipping affect your total.
If cost is a barrier, the [FAQ](https://tinytapeout.com/faq/) explains
prepaid or sponsored coupons. No subsidy or reserved slot is assumed.

1. Review whether you want to publish the RTL. Use a new repository from
   [the official IHP Verilog template](https://github.com/TinyTapeout/ttihp-verilog-template).
   Keep the template's workflows, test Makefile and configuration. Check its
   current license, required attribution, PDK and shuttle tag before publication.
   The template inspected here selects `ttihp27a` and defaults to
   `ihp-sg13cmos5l`. This is a new physical build of the RTL.
2. Unzip [the overlay](Reed-8-TTIHP27a-overlay.zip) into that template.
   Review the five changes. The combined source file is `src/project.v`.
   Set the author field in `info.yaml` to your intended public attribution
   and include the appropriate copyright notices. The current author string
   is the project label. Check top name availability. If it changes, keep
   `info.yaml`, `src/project.v` and `test/tb.v` consistent.
3. Run the template's current test procedure. Enable the required GitHub
   workflows and verify GDS generation, precheck, gate-level test and docs
   for the exact commit. Check fit at 1×1 before purchasing. A larger tile
   choice requires updated metadata and a fresh build. Only local RTL,
   generic gates and the template-style RTL test ran here.
4. Sign in via GitHub and [create a project](https://app.tinytapeout.com/projects/create)
   with your repository URL. Review the correct shuttle and costs before
   committing. Follow [the operator's submission instructions](https://tinytapeout.com/guides/advanced-workshop/submit-your-design/).
   **Submit a specific passing revision** and check its status. Repeat the
   revision step if you change the design. Creating the project alone is
   insufficient.

The wrapper uses a single rising-edge clock and synchronous active-low
`rst_n`. UI bits 0–3 carry RX, capture, shift and diagnostic in. UO bits
0–5 carry TX, phase bits 0–2, HALT and diagnostic out. Bidirectional
drivers stay off. See [the test](tiny/test.py) for a working serial host.
The shared chip supplies its own pad frame. Do not upload the full die,
the standalone macro, the whole engineering archive or any SCL files.

### IHP direct for a standalone die

The [SG13G2 request form](https://dk.ihp-microelectronics.com/NewOpenSourceRequest.php?Run=915)
lists **29 March 2027** for area requests, including an option without
a pre-existing account. It asks for organization, address, GitHub and area
details. It states the organization and requested area become public after
email verification. Confirm individual eligibility before relying on that
option. IHP [announces tape-in on 18 April 2027](https://www.ihp-microelectronics.com/news/detail/ihp-releases-davinci-open-source-design-rule-checking-drc-for-large-chip-layouts).
These dates serve different purposes.

The [published MPW conditions](https://dk.ihp-microelectronics.com/OpenSourceRequest.php)
show €2,800/mm² for SG13G2 at the time of review. A simple 4 mm² calculation
gives **€11,200** before any applicable extras. This is a planning estimate.
Confirm billable area, actual quote, run threshold, taxes, export terms,
packaging and delivery. The page describes 40 bare dies for a standard
submission. It lists a QFN24 option with a 2 mm square maximum die.
The [20 bond centers](builds/die/io-audit/bonds.csv) are a starting point
for a packaging review. They do not define a package pinout. Resolve the
2 pF output budget including bonds, package, board, receivers and probes.

The low-cost open route requires Apache 2.0 publication and reproducible
open design data. IHP describes a separate private-IP option. Read the
[design repository requirements](https://github.com/IHP-GmbH/Open-Silicon-MPW)
and [submission procedure](https://github.com/IHP-GmbH/Open-Silicon-MPW/blob/main/Submission-process.md).
The available GitHub example names July 2026. Ask IHP for the 2027 category,
identifier and exact submission process. Requesting area does not by itself
submit a verified design. Check the accepted PDK revision, fill and seal
policy, rule decks, third-party rights and all release checks in [RESULTS.md](RESULTS.md)
before sending production data.

**Draft inquiry to IHP**

> I would like to assess an SG13G2 open-silicon submission for a 2.0 × 2.0 mm
> bit-serial CPU with 20 bond pads, including eight supplies. It is an
> unsubmitted development layout. Could you confirm eligibility for an
> independent designer in India, the billable area, terms and dates for the
> 2027 run, the accepted PDK, design identifier, verification and submission
> procedure, and availability of a 20-wire package with a low-capacitance
> test fixture? I can provide a bond map and engineering results for review.
