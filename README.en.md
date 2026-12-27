# JLCEDA PRO Hardware Collaboration Skill (`jlceda-pro-hardware-collab`)

[中文 README](README.md) · [MIT License](LICENSE)

An Agent Skill for hardware engineering collaboration centered on **JLCEDA PRO PCB design**. It covers the full loop from requirement interviews, schematic/PCB design, clean routing, DFM repair, 3D-printed enclosures and threaded inserts, to SMT sourcing, verification evidence and handoff.

## Highlights

- **PCB correctness first**: pin-by-pin netlist checks, official library review, standard-rule DRC 0, save/reopen re-verification, and independent geometry checks on real drill holes/slots (never trust classification thresholds alone).
- **Mandatory PCB industry checks**: P01–P11 placement, R01–R13 routing, and F01–F06 final release checklists. Every item must be recorded as `PASS / FAIL / N/A + evidence`; critical failures are hard stops.
- **Elegant routing**: 45°/arc routing, no 90° or acute angles, geometric centerline when passing between holes, no tangency, no edge-hugging, grouped and symmetric buses, plus checks for current capacity, reference plane integrity, crystals, differential pairs and test points.
- **Official toolchain dependency**: strongly relies on the `easyeda-cli` skill, the official LCEDA-Pro CLI and official JLCEDA component libraries. APIs must be queried progressively through live `doc` output; never invent APIs.
- **Installation check**: before EDA work, check whether the official `easyeda-cli` skill (`https://github.com/easyeda/easyeda-cli-skill`) is installed. If missing, stop and ask the user whether to install it; do not auto-install without consent or silently switch EDA tools.
- **Whole-product / enclosure co-design (ask before PCB starts)**: first ask about the enclosure—existing enclosure or legacy CNC/locating-plate compatibility, whether redesign is allowed, product form factor/grip, process/volume/cost, ergonomics and key/knob/screen/I/O positions, mounting/screws/inserts/clamping, Z stack-up/height limits, thermal/EMC/safety/appearance. Design PCB and enclosure together from the whole-product perspective; never finish the PCB first and retrofit a shell.
- **Mandatory kickoff questions**: screenshot policy (every step / final only / none), KiCad permission (JLCEDA only / auxiliary allowed), soldering preferences and conditions, JLC component library constraints, and whether ordered files may be modified.
- **Competence boundary & task division**: for DDR, signal keep-out areas, high-speed/impedance, RF, precision analog, power/EMC or other high-risk/unfamiliar work, immediately ask the user to choose: A) agent does it, B) user does it, or C) collaborative division.
- **DFM / 3D printing / inserts**: fix CNC thin walls, narrow slots, clamping surfaces and undercuts; create dedicated 3D-print enclosures; select vendor-approved heat-set inserts and verify hole diameter/depth, ≥3 mm wall thickness, ≥14×14 mm flat land, PCB clamp height and screw length.
- **Pre-vendor self DFM audit**: before uploading/ordering, run `scripts/audit_stl_dfm.py` for 3D-print STL (watertight/manifold/single shell/no degenerate triangles, inward-normal ray wall thickness ≥1 mm, bbox) and check overhang/bridge/narrow slot/inserts; perform matching PCB/CNC self-audit. Failed audits block upload/order.
- **Sourcing & SMT optimization**: split SMT and hand-soldered parts based on user soldering conditions; verify live stock; substitute with equivalent package/parameters; generate SMT-only BOM/CPL without overwriting the complete BOM.
- **Reproducible handoff**: raw DRC/geometry/STL/Gerber/stock evidence, real screenshots (per user preference), and an explicit unverified-items section.

## Repository layout

```text
jlceda-pro-hardware-collab/
├── SKILL.md
├── README.md                 # Chinese README
├── README.en.md              # English README
├── LICENSE                   # MIT
├── assets/
│   └── pcb-review-record.md  # Mandatory P/R/F check record template
├── references/
│   ├── workflow.md
│   ├── whole-product-design.md
│   ├── pcb-industry-standards.md
│   ├── competence-and-division.md
│   ├── easyeda-official-cli.md
│   ├── dfm-checklists.md
│   ├── sourcing-and-smt.md
│   └── evidence-and-handoff.md
└── scripts/
    ├── check_stl.py          # Stdlib binary STL inspector
    └── audit_stl_dfm.py      # Pre-vendor DFM audit (mesh health + wall thickness)
```

## Progressive disclosure

`SKILL.md` contains only the entry point, mandatory questions, workflow and hard gates. Detailed rules live in `references/` and are loaded only when the matching stage is reached:

| Stage | Required references |
| --- | --- |
| Whole-product / enclosure co-design before PCB | `references/whole-product-design.md` |
| Kickoff / baseline | `references/workflow.md` §0–§2 |
| Competence boundary / high-risk design | `references/competence-and-division.md` |
| PCB / EDA | `references/easyeda-official-cli.md`, `references/pcb-industry-standards.md`, `references/dfm-checklists.md` |
| CNC / 3D printing / inserts | `references/dfm-checklists.md`, `references/workflow.md` |
| Sourcing / SMT | `references/sourcing-and-smt.md` |
| Verification / handoff | `references/evidence-and-handoff.md` |

## Usage

Place this repository in your agent skills directory, for example:

```bash
git clone https://github.com/wrtx-dev/jlceda-pro-hardware-collab.git \
  ~/.agents/skills/jlceda-pro-hardware-collab
```

For a PCB task, the agent must read `SKILL.md` first and then load stage-specific references. If any hard gate is unsatisfied—unanswered mandatory questions, unavailable official skill/CLI, failing DRC or independent geometry, missing industry checklist records, or mismatched insert/clamp geometry—the agent must stop and confirm with the user.

The STL checker and pre-vendor DFM audit can be used standalone:

```bash
python3 scripts/check_stl.py your.stl --expect-size 88,88,10.1
python3 scripts/audit_stl_dfm.py your.stl --min-wall 1.0 --samples 700 --expect-size 88,88,10.1
```

## Requirements & limitations

- Requires a writable local workspace and command-line environment. EDA tasks require JLCEDA Pro and its official CLI; load the available `easyeda-cli` skill first.
- Offline by default; never places real orders or reads undeclared credentials.
- This skill codifies process and checks—it does not replace vendor DFM review, physical prototyping, assembly tolerances or ergonomic validation. Unverified items must be listed in every handoff.
- Precedence: project `AGENTS.md`, component datasheets, current vendor pages and live tool outputs. Stop and confirm when they conflict.

## License

Released under the [MIT License](LICENSE).
