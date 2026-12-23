# Porting Reed-8 to an SCL shuttle

## What the public material establishes

[NoSlack Labs](https://noslacklabs.com/) lists S8 under Silicon as prepared
for a 1.2 µm shuttle with a 2 × 2 mm die, pending signoff and silicon data.
The repository is marked private. Only those published goals informed this
project. Reed-8 has its own ISA, hardware and tests. No compatibility or
S8 fabrication claim is implied.

The [eChipHub announcement](https://echiphub.in/wp-content/uploads/2026/10/MPW_shuttle1_poster.png)
linked from [eChipHub](https://echiphub.in/) describes Shuttle I for
1.2 µm and 0.8 µm using open-source EDA tools. This project targets the
1.2 µm option. The poster calls for initial design review under the tapeout
form including silicon number and DRC evidence, a verification report,
corrections and final fabrication-ready GDS via eChipHub. Dates are tentative
and acceptance depends on qualification, capacity and terms. Check the
active call before planning a slot. A named tool/version allowlist and the
complete submission form were unavailable for verification.

The [government release](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2288610)
describes Aadhaar-authenticated 1.2 µm kit download. The public
[download and submission portal](https://verify.echiphub.in/) led to sign-in.
Account creation alone establishes neither kit rights nor fabrication access.
Confirm the actual license, permitted users, storage, derived data and
redistribution terms before using any kit. No kit files were used or included.

[SCL's general schedule](https://www.scl.gov.in/MPWSchedule.html) covers
other process categories and describes feasibility review, a silicon
number, revision marks, seal ring, clean GDSII and required reports.
Do not apply its dates, voltages or direct transfer procedure to this
call without confirmation from the program.

## Physical design gates

1. Obtain authorized access to the relevant call, approved process revision,
   tool rules, PDK, cell and pad views, frame and checklists. Confirm design
   eligibility, silicon ID allocation, deadlines and secure submission route.
2. Confirm allowed die size and its boundary definition. Budget 2000 × 2000
   µm gross including pads and seal as a design assumption. Public material
   reviewed did not verify that dimension as a rule or reveal usable area.
   For uniform total per-edge exclusion d the inner square has side 2000−2d
   µm. Use actual frame polygons, offsets, power grid, blockages and target
   utilization before comparing placed cell area. Never treat 4 mm² as core.
3. Allocate three input pads and four output pads plus all mandatory supply,
   ground, corner, filler, ESD and test structures. Confirm clock pad, drive,
   loading, voltage domains, unused slots, bond map, seal and mark keepouts.
   Add a technology wrapper. Review synchronous reset timing and host setup
   and hold across the package. Plan scan or an approved functional test.
4. Map with qualified cell models. Constrain the clock, uncertainty, IO
   delays, transition and loads for the actual host. Check equivalence,
   place, synthesize the clock tree, route and extract. Check setup and hold
   across required corners, pad timing, power integrity and routing margins.
   Record mapped and placed areas and worst slack with tool and kit versions.
5. Integrate the approved frame, silicon ID and revision structures. Run
   required DRC, LVS, electrical, density, antenna and final stream checks
   on the integrated design. Compare extracted behavior to the pin tests.
   Archive GDSII, checksums, reports, forms and pin/test documentation per
   the licensed checklist. Resolve review findings before any final submission.

No account creation, submission, outreach, physical implementation, signoff
or silicon testing occurred. All steps above remain future work.
