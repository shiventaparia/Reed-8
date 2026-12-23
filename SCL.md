# Reed-8 for SCL C1D

**Status — SCL physical implementation blocked.** No SCL process kit, qualified
local toolchain or silicon ID was available. No PDK access, registration or
shuttle slot is assumed. The IHP development layout is incompatible with SCL.

## Target and access

[SCL's 1.2 µm page](https://www.scl.gov.in/pdk.html) directs designers to
[eChipHub](https://echiphub.in/) for the kit. Its [PDK portal](https://verify.echiphub.in/)
and [contact page](https://echiphub.in/contact/) are the relevant starting points.
A draft for registration support is below. No message was sent.

> Subject — Access to the 1.2 µm PDK and MPW design review
>
> Hello eChipHub team,
>
> I could not complete registration. I am developing Reed-8, a single-clock
> bit-serial CPU with external memory. I am targeting a 2 × 2 mm die using
> open-source EDA tools. Could you help me complete registration and confirm
> individual eligibility, the applicable 1.2 µm kit and frame revision, the
> silicon number process, required verification tools, forms and the next
> review window? I have RTL and simulation evidence and would like to perform
> the physical implementation using the approved kit.
>
> Thank you.

The [general SCL MPW page](https://www.scl.gov.in/MPWSchedule.html) describes
other process options. Confirm the separate eChipHub call, its deadlines and
submission channel before committing to a date. The 2 mm target here comes
from the project brief and the [chipflow C1D profile](https://github.com/noslacklabs/tapeout-automation/blob/043c29aeab4cf42b6bdf7b746d7e78146f86f1a7/docs/scl-target.md).
The program must confirm applicability to a specific shuttle.

## Implementation contract

[chip.toml](chip.toml) selects `scl_c1d`, profile 0.1.0, frame
`scl-c1d-2mm`, RTL top `reed8_chip` and the development identifier
`OS0000`. This is a placeholder. [pads.toml](pads.toml) and the public
profile give the following frame positions. These are die slots. A package
pin map requires separate approval.

| Slot | Side | Port or rail | Pad | Core driver |
|---:|---|---|---|---|
| 1 | South | tx | OPAD04 | INVR04 |
| 2 | South | rx | IPAD2D | — |
| 3 | South | phase[0] | OPAD04 | INVR04 |
| 4 | South | clk | IPAD30 | — |
| 5 | East | phase[1] | OPAD04 | INVR04 |
| 6 | East | reset | IPAD3D | — |
| 7 | North | phase[2] | OPAD04 | INVR04 |
| 8 | North | diag_capture | IPAD2D | — |
| 9 | North | diag_out | OPAD04 | INVR04 |
| 10 | North | diag_shift | IPAD2D | — |
| 11 | West | halted | OPAD04 | INVR04 |
| 12 | West | diag_in | IPAD2D | — |
| 13, 14 | West | VDD, VSS | PVDD01, PVSS01 | — |
| 15, 16 | East | VDD, VSS | PVDD01, PVSS01 | — |

The inverting driver and output pad cancel logically. The public-profile
test instantiates the generated wrapper with logical driver aliases and
ideal pad polarity. It exercises the outputs using the same seven pin tests.
The real physical build resolves driver pins from Liberty and places the
foundry cells. Keep the preview models out of synthesis.

The 2000 × 2000 µm boundary includes the pad frame. The profile reserves
13 rows × 304 sites. At 4.2 × 48.7 µm per site, the gross site area is
808,342.08 µm². Real occupancy requires mapped cell widths, power and
routing margins, driver placement and clock buffers. It cannot be inferred
from generic gate count or the IHP layout.

## Clock and host assumptions

- One rising-edge 1 MHz development clock, 50% duty, 2.5 ns input transition
  and 1 ns uncertainty. Reset is active high and synchronous.
- The host samples 300 ns after each rising edge and drives the next RX
  bit at the falling edge. Input arrival spans 450–550 ns from the prior
  rising edge. The desired stable window for outputs is 250–350 ns. With
  the following rising edge as the reference, output delays are 650 ns
  minimum and 750 ns maximum. Timing budgets include 50 ns either side
  of the nominal sample.
- The provisional SCL external load is 20 pF per output. The profile
  translates this to 0.9937 pF at each output driver for a core-only check.
  The warning in [the profile report](build/profile/profile.json) is
  important. Pad propagation and the package have yet to be modeled.
  Recheck every input, especially clock and reset. The IHP 2 pF budget
  applies only to the separate SG13G2 die.

## Gates before any submission

1. Obtain the eligible kit and its approved tool and checker versions,
   the actual tapeout form, PDK storage terms, silicon number, frame,
   package rules and required reports. Keep any licensed material and
   derived files in an approved location outside this public repository.
2. In a permitted working copy, review the exact chipflow version, check
   tool and process-file fingerprints against the approved installation
   and run [the SCL script](scripts/scl.sh) as described in [BUILD.md](BUILD.md).
   Hashes and a writable development configuration alone do not establish
   that a library is qualified.
3. Review cell mapping, equivalence, placement, routing, power continuity,
   clock skew, pad loads, external setup and hold, antenna, density, ESD,
   electrical limits, power integrity and extraction correlation. Resolve
   `SCL-C1D-RCX-001` with the kit provider before relying on extracted timing.
4. Confirm the actual ID and revision marks, seal, package bond drawing,
   test approach and all forms. Run the approved DRC and LVS decks and
   presubmission checker on the exact final stream. Address every finding,
   preserve the release hashes and obtain review approval. Follow the
   current portal instructions for submission.
5. Fabrication, packaging and bench characterization are subsequent
   activities. No maximum frequency, yield or measured power is claimed.

The supplied [original port notes](docs/original-SCL.md) document the earlier
design stage. The current pin plan includes diagnostics in the five slots
left over by the bare CPU.
