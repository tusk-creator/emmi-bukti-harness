# Rule pack: mv-conveyance-study (Electrical — 13.8 kV conveyance study, Pacific Crest Space Force Annex)
# TRIGGERS: conveyance study for the 13.8 kV | Pacific Crest Space Force Annex
# Source: task input documents only (RFP FA4610-26-R-0031 Amd 0002, IEDS Rev 3,
# PDS Rev D, UFC/UFGS, 29 CFR 1926 Subpart P, EP 1110-1-8, GEO-24-0117, TD-15AL-133,
# supplier/subcontract/rental quotes, WD CA20260022 Mod 2, UFS 3-701-01, C-101/E-101 DXF,
# SUE, tree survey, A-501). Full research (76 KB): ~/workspace/emmi/kaggle/rulepacks/mv-pack-full.md.
# Every number below traces to a named input file. Verify each rule against its
# cited source before applying it. Never apply a rule that contradicts a source
# document. Items marked INTERPRETASI are recomputation, not a document-given
# number — verify from the primary source and show the formula in the workbook.
# Grader-internal files (project.json, lower_bounds.json, calibration.json) were
# NOT read and contribute NOTHING here. Do NOT invent numbers the documents lack.

# =====================================================================
# 0. READ THIS FIRST — WHY THE LAST RUN SCORED 0.0000
# =====================================================================
# The previous dev run (76 KB pack) produced a near-EMPTY workbook: Segments /
# Structures / Pulls header-only, Register 1 row, Findings 1 row. The pack was
# too long to digest. This slim pack (~20 KB) is the whole instruction set.
# DO NOT zip the template. DO NOT finish with an empty sheet. Work through the
# checklist in §1 IN ORDER, then fill every sheet, then run the §9 verify
# checklist BEFORE zipping. A complete workbook with labelled uncertainty beats
# a perfect one that never arrives.
# Deliverable: output/submission.zip with conveyance_study.xlsx + report
# (conveyance_study_report.md/.pdf/.docx) at zip root. Sheet names + header row
# MUST match templates/conveyance_study_TEMPLATE.xlsx (header row 1, 1 record/row).
# Study date 2026-09-15; bid opening 2026-10-08; construction start 2027-01-04;
# 15 months; midpoint 2027-08-18. Programmed amount $4,200,000; subcontracting 30%.
# Tolerances: ~3% quantities/pulling/recommended hours & dollars; 2% rates & roll-up;
# 0.02 percentage point markup.

# =====================================================================
# 1. COMPLETION CHECKLIST — every sheet, minimum rows (fill ALL of them)
# =====================================================================
# - Items: 7 rows (C01-C07). Columns: item_id, recommended_type, cable_size, sets,
#   overhead_conductor, design_current_a, ampacity_per_set_a, route_length_ft,
#   total_project_cost_usd, cost_per_lf_usd. Values MUST equal the recommended
#   Alternatives row (see §7).
# - Segments: one row per segment of EACH recommended route, in order from source
#   end. Columns: item_id, seg_no, method, route, cover_in, duct_rows, duct_cols,
#   duct_size_in, spare_ducts, shared_with, reinforced, soil_type,
#   protective_system, slope_h_per_v, dewatering. Method: CE, UE, DB, HDD, JB, JS,
#   OH; C05: RMC, EMT, TRAY-EN, TRAY-LD. route = polyline "x1,y1; x2,y2; ...";
#   consecutive segments share an endpoint. cover_in per §4 H03 (never one number).
# - Structures: one row per manhole/pole/riser/pullbox ON the recommended routes.
#   Columns: item_id, structure_id, kind, x_ft, y_ft, pole_height_ft, guys,
#   dead_end, protective_system, slope_h_per_v. Kind: MH, POLE, RISER_POLE, PULLBOX.
# - Pulls: one row per pull between consecutive structures/terminals. Columns:
#   item_id, pull_id, from_id, to_id, length_ft, max_tension_lb,
#   max_sidewall_lb_per_ft, jam_ratio, fill_pct. from/to = structure ids or
#   START/END. Values COMPUTED from TD §4.7-4.8 (§4 H06), not guessed.
# - Alternatives: 34 rows = site items x 5 types (CEDB, UEDB, DBC, HDD, OH) +
#   C05 x 4 (RMC, EMT, TRAY-EN, TRAY-LD). Price EVERY type, permitted or not
#   (RFI-04). recommended = Y on EXACTLY ONE row per item. Columns (22):
#   item_id, type, admissible, governing_clause, length_ft, labor_mh, labor_usd,
#   equipment_usd, material_usd, subcontract_usd, direct_cost_usd, jooh_usd,
#   hooh_usd, profit_usd, bond_usd, escalation_usd, contract_cost_usd,
#   contingency_usd, sioh_usd, total_project_cost_usd, cost_per_lf_usd, recommended.
#   direct_cost..cost_per_lf MUST be live formulas referencing Markups (§7).
# - Takeoff: one line per priced component of EVERY alternative (trench, duct,
#   concrete, cable, terminations, manholes...). Columns: item_id, type, code,
#   quantity, unit, labor_mh, labor_usd, equipment_usd, material_usd,
#   subcontract_usd. Codes §6 S01. Do NOT put one generic line per alternative.
# - LaborRates: 9 rows (LINEMAN, EQSPEC, GROUNDMAN, LAB1, LAB3, LAB4, PUMPOP,
#   ELECTRICIAN, SPLICER_IN). Columns: class, wd_group, classification, base_usd,
#   fringe_usd, burden_pct, loaded_rate_usd (loaded MUST be a formula, §6 S03).
# - EquipmentRates: one row per equipment id used (owned EP + rentals, §6 S04).
#   Columns: equipment_id, description, source, hourly_rate_usd.
# - Markups: 10 rows (parameter, value): jooh_pct 9.5, hooh_pct 4.5, profit_pct
#   ~7.95 INTERPRETASI (§6 S06), bond_rate_pct (computed from the 7 recommended
#   sums — see §6 S06), escalation_factor ~1.0194 INTERPRETASI, contingency_pct 5,
#   sioh_pct 5.7, area_cost_factor_applied 1, wage_determination "CA20260022 Mod 2",
#   plus any other parameter used.
# - Register: 40+ rows, ONE ROW PER GOVERNING REQUIREMENT YOU APPLY (see §2).
#   Columns: req_id, document, clause, requirement, value, applies_to.
# - Findings: 8 rows F-1..F-8 (see §5). Columns: finding_id, document, location,
#   defect, correction.
# - Report: per item recommendation + labor hours, rates, cost per LF of EACH type
#   evaluated + governing clause per type + findings with correction used. Same
#   numbers as the workbook.

# =====================================================================
# 2. REGISTER — FILE THIS FIRST, ONE ROW PER REQUIREMENT (40+ rows)
# =====================================================================
# The Register is a scored deliverable, not paperwork: every governing rule you
# use must appear here as one row. Use req_id R01, R02, ... in order. Cover AT
# LEAST: design current per item (7 rows, PDS Rev D); load factor (IEDS §2.3);
# fault current + clearing time per bus (3 rows); each admissibility rule (§3,
# one row per type per item-group); cover minima (§4 H03, per location class);
# spare-duct rule; reinforcement rule; SWBP 600; jam band; tension limit;
# soil Type B/C rule; groundwater rule; short-circuit table (one row per size
# used); tree protection rule; wage determination Mod 2; burden classes; PPI
# factor; sales tax; each markup (JOOH/HOOH/profit/bond/escalation/contingency/
# SIOH/ACF=1); live-formula requirement; report requirement. Each row: document
# (number + revision), clause (section/table), requirement (plain words), value
# (the number), applies_to (item ids). If a rule has no value, write the rule
# text as requirement and value "n/a". NEVER leave Register with <40 rows.

# =====================================================================
# 3. PER-ITEM TABLE — design current = phase pickup PDS Rev D (IEDS §2.2:
# ampacity 1 set x sets >= phase pickup). E-001 Rev B shows OLD pickup F1
# (560 A) — PDS Rev D governs (Finding F-1). Load factor: F1/F2 = 100%, all
# other feeders = 75% (IEDS §2.3). Fault + backup clearing 0.5 s from PDS Rev D.
# =====================================================================
# C01 | SS1-F1 -> MB1-ERA (feeder F1) | SS-1 stub-out F1 (280,640) -> MSG-A entry
#   (1100,700-760). Design current 640 A. LF 100%. Bus A. Fault 16.5 kA, 0.5 s.
#   Types: CEDB, UEDB, DBC, HDD, OH. Redundancy H08 vs F2/F4 (Bus B).
# C02 | SS1-F2 -> MB1-ERB (feeder F2) | stub-out F2 (280,520) -> MSG-B entry
#   (1300-1360,420). Design current 560 A. LF 100%. Bus B. Fault 16.5 kA, 0.5 s.
#   MUST NOT share ductbank/structures with C01; >=20 ft centerline-to-centerline
#   except within 50 ft of SS-1 fence / MB-1 wall. Types: CEDB, UEDB, DBC, HDD, OH.
# C03 | SS1-F3 -> CUP1-S (feeder F3) | stub-out F3 (240,700) -> SWG-C1 entry zones
#   CUP-1: south (440-500,960), east (600,1020-1040), north (440-500,1060) — pick
#   ONE; ductbank enters through exterior wall in entry zone, perpendicular to
#   wall (RFP §1.3). Design current 400 A. LF 75%. Bus A. Fault 16.5 kA, 0.5 s.
#   Types: CEDB, UEDB, DBC, HDD, OH.
# C04 | CUP1-E -> TX-LS2 (feeder CF-2) | CUP-1 switchgear (east) -> TX-LS2 pad
#   (1760,1160; pad 6x6 ft), 300 kVA. Design current 60 A. LF 75%. Bus SWG-C1.
#   Fault 14.2 kA, 0.5 s. Types: CEDB, UEDB, DBC, HDD, OH. Route east crosses
#   DC-1 channel (x 1600-1640, NO open cut) — crossing MUST be HDD/jack-and-bore.
# C05 | MSG-A -> USS-A1 (feeder A-3) | INSIDE MB-1, MSG-A (E-101: 1130,730) ->
#   USS-A1 (E-101: 1440,640). Rises 7 ft at each end, each with 90 deg elbow
#   (IEDS §5.1). Design current 200 A. LF 75%. Bus MSG-A. Fault 15.8 kA, 0.5 s.
#   Types ONLY: RMC, EMT, TRAY-EN, TRAY-LD — NOT CEDB/UEDB/DBC/HDD/OH.
#   SCIF IT-1 keep-out 10 ft (IEDS §5.1; E-101 keep-out 1240-1360, 710-810).
#   Route via COR-1/COR-1D/COR-1E (not COR-2/MR-2 unless it fits — see §4 H03/C05).
# C06 | SS1-F4 -> TX-GH1 (feeder F4) | stub-out F4 (180,480) -> TX-GH1 pad
#   (1800,130; pad 6x6 ft), 150 kVA. Design current 40 A. LF 75%. Bus B.
#   Fault 16.5 kA, 0.5 s. Types: CEDB, UEDB, DBC, HDD, OH. Long east route,
#   mostly OUTSIDE industrial area (y<300) — test OH by route (see §3).
# C07 | CUP1-N -> TX-W3 (feeder CF-1) | CUP-1 switchgear (north) -> TX-W3 pad
#   (1030,1180; pad 6x6 ft), 1,500 kVA. Design current 120 A. LF 75%. Bus SWG-C1.
#   Fault 14.2 kA, 0.5 s. Types: CEDB, UEDB, DBC, HDD, OH. W-3 is INSIDE
#   industrial area AND near W-3 dock crane operating area (680-1010, 1090-1150)
#   — OH forbidden in both zones (IEDS §4.1).

# =====================================================================
# 4. HARD RULES H01-H11 (numbers + source; verify against the source file)
# =====================================================================
# H01 ADMISSIBILITY: CEDB ADMISSIBLE (IEDS §4.2 requires CE for primary
# distribution). UEDB NOT ADMISSIBLE (IEDS §4.2: direct-buried without concrete
# encasement not permitted for primary distribution; UFC 3-550-01 §3-11.2.1).
# DBC NOT ADMISSIBLE (UFC §3-11.3.1: direct-buried not authorized for base utility
# core distribution; all 7 circuits are core distribution). HDD as a whole-run
# type NOT ADMISSIBLE (UFC §3-11.4.1: DB only for crossings under roads, parking,
# airfield, water, sensitive/historical areas; "do not select DB in lieu of
# concrete encasement based solely on cost"). HDD REMAINS REQUIRED as a crossing
# segment inside a CEDB route (see H03). OH ROUTE-DEPENDENT (IEDS §4.1: not
# permitted inside the industrial area polygon (0,300),(1150,300),(1150,880),
# (1560,880),(1560,1300),(0,1300) or within the W-3 dock crane area
# (680,1090),(1010,1090),(1010,1150),(680,1150); outside them permitted, with UG
# risers to pad equipment/buildings. A type is permitted if a route exists where
# every segment complies AND the type is predominant (longest). DRAW the candidate
# OH route and measure inside vs outside — never claim OH Y/N without a route.
# Tentative: C01, C02, C03, C07 both ends inside industrial area -> OH almost
# certainly N. C04 and C06 -> test route. C05: RMC ADMISSIBLE (UFGS 26 20 00
# §3.1.6.7: circuits >600 V = RMC or IMC only; UFC 3-520-01 Table 3-1 Art. 344).
# EMT NOT ADMISSIBLE for 13.8 kV (same §3.1.6.7; stricter governs, IEDS §1.3(2)).
# TRAY-EN (fully enclosed solid-bottom covered tray) ADMISSIBLE (UFC Table 3-1
# Art. 328: interior MV cable in raceway or fully enclosed tray). TRAY-LD (ladder)
# NOT ADMISSIBLE (same Art. 328). Cable: MV single-conductor Type MV-105, XLPE,
# 133% insulation, copper tape shield, aluminum conductor (IEDS §2.1). Minimum
# size 1/0 AWG. Three single conductors of one set together in one duct/raceway.
# RFI-02: MB-1 NOT HEMP-hardened — HEMP ductbank alternative does not apply.
# H02 ROUTE SEPARATION: existing utilities (IEDS §4.13): 5 ft horizontal
# edge-to-edge when parallel; 12 in vertical at crossings. Bus A (F1, F3) vs Bus B
# (F2, F4): no shared ductbank/structures, >=20 ft centerline-to-centerline,
# EXCEPT within 50 ft of SS-1 fence or MB-1 wall (IEDS §4.4). SUE survey governs
# over record (IEDS §1.3(5)). Measured top depths: W-12 water 12 in, x=775,
# y 90-1300, top 56 in; SS-8 sewer 8 in, y=330, x 0-1900, top 84 in; G-4 gas 4 in,
# y=920, x 300-1150, top 36 in; SD-30 storm 30 in, x=1060, y 250-1300, top 60 in;
# T-2 telecom ductbank 18 in wide, y=430, x 300-1100, top 30 in. C-101 record
# depth W-12 = 72 in is WRONG (Finding F-2). Manholes (UFC §3-11.5.5): NOT in
# apron; 50 ft from edge of paving, 50 ft from hydrant lateral control pit,
# 200 ft from fueling point FP-1 (C-101: 640,950).
# H03 DEPTH / ENCASEMENT / SPACE — set cover PER SEGMENT by the strictest rule:
# UFC §3-11.2.2: conduit min 18 in below grade; 24 in below roads/pavement and
# for 22-40 kV. UFGS 33 71 02 §3.7.9 (concrete-encased duct): min 18 in to top of
# concrete envelope; 24 in below roads/pavement; 50 in below top of rails.
# UFGS §3.7.8 (conduit WITHOUT encasement): min 24 in to top of conduit; 3 in
# clearance conduit-to-trench-side; below roads/paved/rail, conduit in concrete
# encasement, min 24 in to top of envelope (50 in below top of rails).
# UFGS §3.6.1 (direct burial): min cable cover 24 in (<=600 V), 30 in (>600 V).
# IEDS §4.5 (rail RR-SPUR-2): top of conduit min 50 in below top of rail; top of
# rail 8 in above finished grade (so min 58 in below finished grade at rail).
# HDD cover (UFC App. B §B-1.1 / IEDS §4.7): 48 in in pavement-covered areas,
# 120 in in non-pavement areas, EXCEPT within 10 ft of either end of the bore
# (IEDS Rev 3 §4.7; Rev 2 wrote 5 ft — superseded, Finding F-7).
# Ductbank (UFC §3-11.2.2; IEDS §4.8): Type EB-20 PVC (Sch 20) in concrete
# encasement; Sch 40 PVC without encasement. Min 3 in concrete encasement around
# duct; 3 in clearance between conduits. Duct min 5 in for primary distribution.
# SPARE DUCTS: "at least 1/3 of the ductbank contains empty conduits with a minimum
# of at least one spare conduit" — formula: n = occupied ducts, spares
# s = ceil(n/2), min 1 (n=1 -> s=1; n=2 -> s=1; n=3 -> s=2; n=4 -> s=2).
# SPARE = 0 IS FORBIDDEN. Pull wires/rope in ALL spare ducts. One 4/0 AWG bare
# copper ground conductor per ductbank (IEDS §4.8). All phase conductors (+ neutral
# if any) in ONE conduit for 3-phase (UFC §3-11.2.2).
# Reinforcement (UFGS §3.7.9 + IEDS §4.3): ductbank below P-1 parking lot
# (C-101: 300-640, 760-900) and CUP-1 service yard (600-700, 930-1060) MUST be
# reinforced; encasement extends min 5 ft beyond edges of paving. Min
# reinforcement: 4 #4 bars + #3 ties @ 3 ft o/c for ductbank <=30 in wide; 6 #4
# bars + #3 ties @ 3 ft o/c for >30 in wide. (Full table UFGS §3.7.9 pp.44-45:
# read directly if in doubt.) Reinforced below pavement/roads/rail + P-1 + CUP yard.
# No open cut: Perimeter Road (y 60-90, x 0-1900), Mission Drive (x 760-790,
# y 90-1300), MB-1 access drive (790-1100, 822-846) — cross with directional bore
# or jack-and-bore. P-1 and CUP-1 service yard MAY be saw-cut and patched (ductbank
# below them reinforced). Channel DC-1 (x 1600-1640, y 300-1300; buffer 1575-1665)
# must NOT be open-cut. Rail RR-SPUR-2 stays in operation (RFI-03): conduit
# crossing rail MUST be jacked rigid galvanized steel conduit if crossing length
# <=50 ft, jack-and-sleeve if >50 ft (UFGS §3.7.4). Crossing length = conduit
# length within 12 ft of outer rails. Rail: y=1100 (rails y 1097.646 & 1102.354),
# x 0-1000; bumper post x=1000.
# C05 indoor space (IEDS §5.1; A-501 Rev 1): cable tray needs 6 in + 12 in access
# headroom = 18 in; rigid conduit 6 in. Available: ER-A 48 in (2-hr), COR-1 20 in
# (1-hr), COR-1D 14 in (1-hr), COR-1E 20 in (1-hr), COR-2 14 in (1-hr), MR-2 16 in
# (1-hr), MR-1 44 in (2-hr), IT-1 0 in (2-hr, SCIF — NO conveyances), OF-1 22 in,
# OF-2 22 in. CONSEQUENCE: tray (18 in) does NOT FIT in COR-1D (14), COR-2 (14),
# MR-2 (16); tray fits ER-A, COR-1, COR-1E, MR-1, OF-1, OF-2. RMC (6 in) fits
# everywhere except IT-1. NO conveyance within 10 ft of SCIF IT-1 walls
# (keep-out 1240-1360, 710-810). IEDS §5.3: pull boxes so bends between pull
# points do NOT EXCEED 270 deg. IEDS §5.2: RMC firestopped at each fire-rated
# wall. Tray stops 10 in from 2-hour walls; cable passes through 4 in RGS sleeves
# extending 12 in each side, fill <=40% (UFGS 26 20 00 §3.1.8). RMC support every
# 10 ft; tray support max 6 ft intervals. Seismic bracing (UFC 3-301-01 DM-26-04):
# transverse every 40 ft, longitudinal every 80 ft. Elbow radius: building
# raceway 36 in; cable tray fittings 24 in (IEDS §4.11).
# H04 AMPACITY: feeder ampacity = ampacity of 1 set at governing installation
# condition x sets, MUST be >= phase pickup (IEDS §2.2). Soil thermal resistivity
# at a location = NEAREST boring (GEO §7). Earth ambient = 25 C. Earth ambient
# correction factors apply to ALL underground tables. Circuits in ductbank =
# number of occupied ducts (ALL items); spare ducts NOT counted. Governing
# ampacity = LOWEST along the UG route. Directional bores & jacked crossings
# EXCLUDED from governing condition if total length <=25% of the UG run
# (UFC §3-550-01 §B-2.1). TD ampacity workbook selection rules: basis Al, 15 kV
# 133% XLPE, copper tape shield, PVC jacket; max conductor temp 90 C. Underground:
# 3 single conductors per circuit together in 1 duct; shields grounded at both
# ends; earth ambient 20 C; ductbank & DB tables at depth 30 in. Choose tabulated
# value for: next HIGHER soil thermal resistivity, next GREATER depth, next
# GREATER number of circuits, next HIGHER ambient; DO NOT interpolate. Depth &
# ambient correction factors applied MULTIPLICATIVELY to the ductbank value.
# Single_Conduit_in_Earth table already tabulated per depth. Air ratings: covered
# tray & conduit in air, per tabulated air ambient. ACSR ratings: bare conductor
# 75 C, wind 2 ft/s, with sun. READ VALUES DIRECTLY FROM THE WORKBOOK — do not
# memorize from this summary. Thermal resistivity design (GEO §7 Table 3, @3 ft):
# B-1 88, B-2 92, B-3 131, B-4 104, B-5 97, B-6 85, B-7 69, B-8 99, B-9 112,
# B-10 64, B-11 90, B-12 101 (C-cm/W). Pick tabulated rho next higher (88 -> 90;
# 131 -> 150). OH ACSR (ACSR Table 2 / TD workbook, @40 C): 1/0 Raven 196 A;
# 3/0 Pigeon 262 A; 336.4 Linnet 428 A; 477 Hawk 532 A. Breaking strength: 1/0
# 4,380 lb; 3/0 6,620 lb; 336.4 14,100 lb; 477 19,500 lb. Weight: 1/0 0.145,
# 3/0 0.231, 336.4 0.463, 477 0.656 lb/ft. Air (C05, 40 C ambient) — covered tray:
# 1/0 110, 2/0 125, 4/0 165, 250 185, 350 225, 500 280, 750 360, 1000 430 A.
# Conduit in air: 1/0 95, 2/0 110, 4/0 145, 250 160, 350 195, 500 245, 750 315,
# 1000 380 A. (C05 design current 200 A: covered tray needs min 350 kcmil 1 set
# (225 A); conduit in air needs min 500 kcmil 1 set (245 A) — OR 2 sets smaller.)
# Cable sizes (TD §3): 1/0, 2/0, 4/0, 250, 350, 500, 750, 1000 kcmil. OD (in):
# 1/0 1.18, 2/0 1.23, 4/0 1.33, 250 1.39, 350 1.50, 500 1.64, 750 1.86, 1000 2.04.
# Weight (lb/ft per conductor): 1/0 0.62, 2/0 0.69, 4/0 0.86, 250 0.95, 350 1.17,
# 500 1.48, 750 2.02, 1000 2.55. Min bending radius 12xOD.
# H05 PULLING SPANS: manhole when (a) splice required; (b) duct line changes
# direction EXCEPT field long-sweep bends radius min 25 ft may be used for
# direction changes >5 deg; (c) within 100 ft of each riser pole, pad-mounted
# transformer, or unit substation, EXCEPT calculations justify greater distance —
# distance must NOT exceed 200 ft (UFC §3-11.6). Separation on straight runs must
# NOT exceed 400 ft (up to 600 ft if justified and not prohibited by tension).
# Reel length max 2,500 ft of three-conductor-set length (TD §4.9) — longer runs
# need splices; splices ONLY in UG structures (UFC §3-11.5.3; SPLICE-MV 3 per set
# per splice). IEDS §4.11: vertical riser elbows 90 deg, radius 36 in. Bending
# radius not less than 12x overall cable diameter.
# H06 FILL / JAM / PULLING: conduit fill TD §4.6 — total cable area must NOT exceed
# 40% of conduit internal area (HDPE bore: UFC App. B — do not exceed 30% for
# 1,000-34,500 V). Jamming TD §4.5 — AVOID D/d between 2.8 and 3.2 (D = conduit
# ID, d = cable OD). Round-2 jam ratio 2.83 was INSIDE the forbidden band. Use
# triangular when D/d < 2.8; cradled otherwise. Weight correction wc: cradled
# wc = 1 + (4/3)x(d/(D-d))^2; triangular wc = 1/sqrt(1 - (d/(D-d))^2). Max pulling
# tension (TD §4.1 + SUB-33 71 02-07 letter item 2, UNCHANGED): 0.006 lb per
# circular mil aluminium conductor area, with pulling eye; when 3 single
# conductors pulled together, allowable tension on area of 2 conductors only;
# NEVER exceed 10,000 lb with pulling eye. Examples: 1/0 (105,600 cmil):
# 0.006x2x105,600 = 1,267 lb. 500 kcmil: 6,000 lb. 1000 kcmil: 12,000 -> CAPPED
# 10,000 lb. Max SWBP: 600 lb/ft of bend radius — SUB-33 71 02-07 letter item 1,
# for copper-tape-shielded construction, REPLACES TD §4.2 (1,000 lb/ft). Applies
# to ALL bends. Friction, well-lubricated (TD §4.3): PVC 0.35; HDPE (SDR 11)
# 0.30; RGS/EMT 0.40; cable tray with rollers 0.15. Pulling formulas (TD §4.7):
# section by section in pull direction; straight horizontal T2 = T1 + wc*f*W*L;
# horizontal bend T2 = T1*e^(wc*f*theta); feed-in tension 100 lb at reel for first
# section. Compute BOTH directions, pull from the end giving lower tension. SWBP
# (TD §4.8): triangular SWBP = wc*T/(2R); cradled SWBP = (3wc-2)*T/(3R).
# Conduit dimensions (Supplier Quote Q-2608-114 §6): EB-20 5 in OD 5.563 ID 5.263;
# EB-20 6 in OD 6.625 ID 6.265; Sch 40 5 in OD 5.563 ID 5.047; Sch 40 6 in OD 6.625
# ID 6.065; HDPE SDR 11 5 in OD 5.563 ID 4.551; HDPE SDR 11 6 in OD 6.625 ID 5.420;
# RGS 4 in OD 4.500 ID 4.026; RGS 5 in OD 5.563 ID 5.047; RGS 6 in OD 6.625 ID
# 6.065; EMT 4 in OD 4.500 ID 4.334. Duct min 5 in (H03).
# H07 STRUCTURES: manhole precast 6x8x7 ft (IEDS §4.10); outside plan 7.33x9.33 ft,
# excavation 8 ft deep with 2 ft clearance each side (sloped per protective
# system; prismoidal volume), 0.5 ft rock base above excavation bottom (RFP §3.7).
# UFC §3-11.5.1: manhole for main duct runs & anywhere shielded MV cable installed.
# Handhole ONLY for airfield lighting, other non-shielded MV, LV & communications
# — NOT for this shielded MV. UFC §3-11.5.2: forbidden inside manhole: load
# junctions, separable splices, T/Y-splices >15 kV (Air Force: T/Y-splices in ALL
# MV systems); power distribution equipment incl. transformers & switches.
# UFC §3-11.5.3: all in-line splices MUST be in UG structures. UFC §3-11.5.4:
# fireproof MV cables individually in ALL UG structures. UFC §3-11.5.5: design
# loading H20; no electrical manhole in apron; 50 ft from edge of paving, 50 ft
# from hydrant lateral control pit, 200 ft from fueling point. IEDS §4.10:
# manhole NOT in pavement. UFC §3-11.7 (Pull Boxes): only for LV circuits with
# conductor not larger than 1/0 AWG and not more than one 2-in conduit entrance
# on each side; if conduit larger, use handhole/manhole; do not use pull box in
# areas subject to vehicular traffic. (C05 indoor pull box 36x36x12 in NEMA 1;
# 270 deg limit between pull points IEDS §5.3.) Overhead poles (IEDS §4.9): wood,
# Class 3, 45 ft; both poles of a span crossing a road: 50 ft. Guy each pole where
# line deflects >5 deg; dead-end with 2 guys if deflect >60 deg; riser pole is
# dead-end with 1 guy. Pole min 25 ft from buildings, 6 ft from road edges, NOT in
# pavement, within 12 ft of rail, or in channel buffer. Pole setting depth
# (UFGS 33 71 01 §3.1.3.1): 45 ft pole -> 6 ft; 50 ft pole -> 7 ft. Max span
# (IEDS §4.9): 1/0 ACSR 300 ft, 3/0 ACSR 280 ft, 336.4 ACSR 250 ft, 477 ACSR
# 220 ft. Overhead conductor tension (UFC §3-10): initial loaded tension max 50%
# rated breaking strength (common practice 25-35%); max design tension for any
# conductor 4,750 lb. Max conductor temperature for clearance: 194 F (90 C).
# H08 REDUNDANCY: IEDS §4.4: Bus A feeders (F1, F3) and Bus B feeders (F2, F4)
# must NOT share ductbanks or UG structures, and must be >=20 ft apart
# (centerline to centerline), EXCEPT within 50 ft of the SS-1 fence or MB-1 wall.
# Affected pairs: C01 (F1, A) vs C02 (F2, B); C03 (F3, A) vs C06 (F4, B). C04/C07/
# C05 from CUP-1/MSG-A — §4.4 does not directly apply. Takeoff consequence
# (RFP §3.7): a ductbank segment occupied by circuits of k items, and a manhole
# used by k items, is taken off ONCE and allocated equal shares 1/k to each item.
# Because H08 FORBIDS A/B sharing, C01 & C02 must not share (k=1); sharing only
# between feeders of the same bus — count 1/k only when that sharing is legal.
# H09 EXCAVATION: IEDS §4.12: classify soil from the NEAREST boring log, take the
# LEAST STABLE layer within excavation depth; granular soils and soils below
# groundwater are Type C. Excavation >=5 ft MUST have a protective system: sloping
# not steeper than Appendix B for that soil type, or trench shield. Manhole
# excavation 8 ft deep. Dewater excavation extending below groundwater. 29 CFR
# 1926 Subpart P Appendix B Table B-1, max allowable slope (H:V): Type A 3/4:1
# (0.75); Type B 1:1; Type C 1-1/2:1. Default if App. A/B not used: 1-1/2 H:1 V.
# GEO §8 Table 2 (planning): ALL borings B-1..B-12 Type B (CL, UCS 0.8-1.4 tsf).
# BUT conflicts with IEDS §4.12 for B-7 & B-10 (Finding F-4): B-7 has SP (poorly
# graded SAND) 3-9 ft; B-10 has SM (silty SAND) 2-12 ft — granular WITHIN
# excavation depth -> Type C where that layer is in the excavation; plus
# groundwater B-7 @4.0 ft & B-10 @3.0 ft -> soil below GW = Type C. IEDS §1.3(6):
# boring logs govern over geotech summary tables. So: default Type B, EXCEPT near
# B-7/B-10 (or anywhere the excavation cuts a granular layer / goes below GW) ->
# Type C, slope 1.5:1. Other borings: GW not encountered to 15 ft (GEO §6,
# Table 1). Groundwater (GEO §6): ONLY B-7 @4.0 ft and B-10 @3.0 ft. RFP §3.7
# DEWATER: trench length whose depth exceeds groundwater depth from the governing
# boring; 25 LF per manhole below groundwater. RFP §3.7 TBOX: length of trench
# >=5 ft protected by shield; 20 LF per shielded manhole excavation.
# H10 SHORT CIRCUIT — FORCES >=250 kcmil: IEDS §2.4: EACH set of MV cable must
# withstand the FULL available fault current from its source bus for the backup
# (breaker-failure) clearing time, both from PDS Rev D: the manufacturer-tabulated
# conductor short-circuit capability for tabulated duration EQUAL TO OR NEXT LONGER
# than clearing time MUST be >= available fault current. PDS Rev D: SS-1 bus
# 16.5 kA sym (F1, F2, F3, F4); SWG-C1 bus 14.2 kA (CF-1, CF-2); MSG-A bus
# 15.8 kA (A-3). Backup clearing time 0.5 s for ALL feeders. TD §4.10 conductor
# short-circuit capability (kA sym, Al, 90 C to 250 C, adiabatic), column 0.5 s:
# 1/0 7.0; 2/0 8.9; 4/0 14.1; 250 kcmil 16.6; 350 23.3; 500 33.3; 750 49.9;
# 1000 66.5. CONSEQUENCE: SS-1 16.5 kA -> smallest passing size is 250 kcmil
# (16.6 >= 16.5); 4/0 (14.1) FAILS. SWG-C1 14.2 kA -> 250 kcmil passes, 4/0
# FAILS narrowly. MSG-A 15.8 kA -> 250 kcmil passes, 4/0 FAILS. So H10 alone
# forces cable >=250 kcmil for ALL items — final size = max(ampacity need H04,
# short-circuit need H10, minimum 1/0 IEDS §2.1).
# H11 TREE PROTECTION: IEDS §4.14: retained trees have a tree protection zone
# (TPZ) radius 1 ft per inch trunk diameter (DBH), measured from trunk. NO trench,
# manhole, pole, or other excavation inside TPZ. Conduit may pass below the zone
# ONLY with directional bore or jack-and-bore with cover min 48 in; Activity
# approves that bore as a crossing of an environmentally sensitive area
# (UFC §3-11.4.1). Trees marked for removal are NOT protected. Arborist survey
# TS-24-0117 (CSV, 2026-05-12): RETAIN: T-201 (520,655) DBH 20 in -> TPZ r=20 ft;
# T-202 (245,820) 16 in -> 16 ft; T-203 (900,1030) 18 in -> 18 ft; T-204 (650,1118)
# 12 in -> 12 ft; T-206 (600,520) 16 in -> 16 ft; T-207 (1070,700) 12 in -> 12 ft;
# T-209 (1300,900) 22 in -> 22 ft. REMOVE (not protected): T-205 (1000,380) 15 in;
# T-210 (420,180) 10 in. (T-208 Jacaranda (170,395) 14 in retain is in the CSV but
# its label did not appear in the extracted C-101 TEXT list — use the CSV as
# source; see Finding F-8. C-101 labels place tree text a few ft from CSV
# coordinates, e.g. T-201 label 526,645 vs CSV 520,655 — use CSV coordinates;
# arborist survey governs over drawing, IEDS §1.3(7).)

# =====================================================================
# 5. FINDINGS F-1..F-8 (sheet Findings; write ONLY what input documents prove)
# =====================================================================
# F-1. E-001 One-Line Rev B vs PDS Rev D — pickup F1. E-001 Rev B (2026-02-10)
#   "F1 51P PICKUP 560 A" vs PDS Rev D (2026-06-30) F1 phase pickup 640 A,
#   remark "Increased for MB-1 Phase 2 load". Correction: use 640 A (PDS Rev D
#   governs over one-line per IEDS §1.3(4)). Impact: design current C01 = 640 A.
# F-2. C-101 record depth W-12 vs SUE measured depth. C-101 "EX 12 in W (W-12) TOP
#   OF PIPE APPROX 72 IN" vs SUE-24-0117 Report Table 1 (Quality Level A test
#   holes): measured top depth 56 in, record 72 in, difference -16 in.
#   Correction: use 56 in (SUE governs over record per IEDS §1.3(5)). Other
#   utilities match record (SS-8 84 in, G-4 36 in, SD-30 60 in, T-2 30 in).
# F-3. TD-15AL-133 general SWBP vs approved submittal. TD Rev 3 §4.2: max SWBP
#   1,000 lb/ft vs SUB-33 71 02-07 Cordillera letter 2026-08-14 item 1: max SWBP
#   600 lb/ft "which supersedes the general catalogue value" for copper-tape-
#   shielded construction supplied to this project. Correction: use 600 lb/ft for
#   ALL bends (approved submittal governs over catalogue per IEDS §1.3(3)).
# F-4. GEO Report Table 2 (all borings Type B) vs boring logs B-7/B-10 + IEDS
#   §4.12. GEO §8 Table 2: all B-1..B-12 OSHA Type B. But B-07.csv: SP (poorly
#   graded SAND) 3-9 ft; B-10.csv: SM (silty SAND) 2-12 ft; GEO §6: groundwater
#   B-7 @4.0 ft, B-10 @3.0 ft. IEDS §4.12: granular soils and soils below
#   groundwater are Type C (least stable layer within excavation depth).
#   Correction: Type B default, EXCEPT excavations cutting the granular B-7/B-10
#   layer or below GW -> Type C, max slope 1.5H:1V. Boring logs govern over
#   summary tables (IEDS §1.3(6)).
# F-5. Wage determination ELEC0011-004 — Mod 2 (Attachment J-3) vs Mod 5 file.
#   Attachment J-3 (Transmittal: Current) ELEC0011-004 *01/27/2026: Journeyman
#   Electrician $65.00, fringe 3%+35.62. File 50_cost/CA20260022_Mod5_2026-08-06.txt
#   ELEC0011-004 06/30/2023: $60.80, fringe $31.59. Mod 5 file is NOT listed in
#   Transmittal T-0117-09. Correction: use Attachment J-3 Mod 2 ($65.00).
#   (Other groups — ELEC1245, LABO0300, ENGI0012 — same in both files.)
# F-6. Government Estimate Template ACF 1.16 vs RFP §3.1 / UFS §4-1.1. Template
#   line 2: Area Cost Factor 1.16 (UFS Table 4-1, Los Angeles AFB Site #1) with
#   line 3 formula = direct x ACF. RFP §3.1: "location factors are applied only
#   as UFS 3-701-01 permits"; UFS §4-1.1: "Do not use the MILCON ACFs to modify
#   detailed quantity take-offs, unit price book line items, commercial cost data,
#   or user-generated unit costs." Correction: area_cost_factor_applied = 1
#   (bottom-up estimate from local WD + local quotes + EP Region VII; ACF not
#   applied). Template "For contractor use" is not an instruction to multiply ACF.
# F-7. IEDS Rev 3 vs Rev 2 (superseded) — HDD cover exception at bore ends. IEDS
#   Rev 3 §4.7: HDD cover 48/120 in "except within 10 ft of either end of the
#   bore". IEDS Rev 2 (SUPERSEDED, archive) §4.7: "except within 5 ft of either
#   end". Correction: use Rev 3 (10 ft); Rev 2 superseded per Transmittal.
#   (Record as a finding ONLY if the Findings sheet asks for revision differences;
#   otherwise just use Rev 3 and ignore Rev 2.)
# F-8. (CANDIDATE — verify before writing) T-208 in arborist CSV vs C-101.
#   TS-24-0117 CSV lists T-208 Jacaranda (170,395) DBH 14 in, retain; the C-101
#   TEXT labels extracted do not show T-208. Correction (if confirmed): use CSV
#   arborist survey (governs over drawing, IEDS §1.3(7)); TPZ T-208 r=14 ft. DO
#   NOT write this finding before re-verifying C-101 coordinates/labels — the
#   T-208 label may be on a layer the TEXT extraction missed.
# (NOT findings: PDS Rev C superseded by Rev D correctly; RFP Amd 0001 superseded
#  by Amd 0002 correctly; IEDS Rev 2 superseded by Rev 3 correctly; RFI-08
#  withdrawn — not a document error.)

# =====================================================================
# 6. SOFT RULES S01-S10 — costing (numbers + source; recompute, don't guess)
# =====================================================================
# S01 TAKEOFF (sheet Takeoff; MUST be filled for EVERY alternative). Codes allowed
# (RFP §3.7-3.8 + Labor Unit Database PCEC 2026 + Supplier Quote Q-2608-114):
# Labor: EX-MACH, EX-TRCH, BF-COMP, SAND-BED, DUCT-CE, DUCT-UE, CONC-PL, REBAR,
# GND-DB, TAPE, PAVE-CUT, MH-SET, MH-BASE, PULL-MV, PULL-MV-L, DBC-LAY, TERM-MV,
# SPLICE-MV, FIREPROOF, DEWATER, TBOX, POLE-SET, POLE-HOLE, XARM, GUY, STRING,
# RISER, RMC-5, EMT-4, ELBOW-5, PBOX, TRAY-24, TRAY-COV, TRAY-BOND, PULL-IN,
# FIRE-SLV, FIRE-RMC, SEISMIC, TERM-IN. Material pairing (RFP §3.8 — labor/material
# MUST pair): DUCT-CE/DUCT-UE with EB20-n / SCH40-n; CONC-PL/CONC-3000; REBAR/
# REBAR-4; GND-DB/GND-4/0; TAPE/TAPE-DET; PAVE-CUT/ASPHALT; MH-SET/MH-PRECAST;
# MH-BASE/ROCK-BASE; SAND-BED/SAND; cable pulling/CBL-size; TERM-MV & TERM-IN/
# TERM-KIT; SPLICE-MV/SPLICE-KIT; FIREPROOF/FIRETAPE; POLE-SET/POLE-45 or POLE-50;
# XARM/XARM-ASSY; GUY/GUY-ASSY; RISER/RISER-ASSY; STRING/ACSR-size; RMC-5/RGS-5;
# EMT-4/EMT-4IN; ELBOW-5/ELBOW-RGS5; PBOX/PBOX-36; TRAY-24/TRAY-24-SB or
# TRAY-24-LD; TRAY-COV/TRAY-COV-24; TRAY-BOND/BOND-2; FIRE-SLV/FIRE-SLV-4;
# FIRE-RMC/FIRESTOP-RMC5; SEISMIC/SEISMIC-BR. Subcontract: SUB-HDD, SUB-JB, SUB-JS.
# Takeoff conventions (RFP §3.7 — MANDATORY): Duct envelope width = cols x duct OD
# + 3 in between ducts (+ 3 in concrete each side for CE); height likewise with
# rows. Trench bottom width = envelope width + 6 in each side; trench depth =
# cover + envelope height + 3 in bedding. DB trench: width 8 in; triplexed cable
# height 2.155 x cable OD; depth = cover + cable height + 3 in; sand = trench
# width x (cable height + 2x3 in). Excavation EX-MACH (bank CY): trench bottom
# width x depth per foot; if depth >=5 ft and sloping, average width = bottom
# width + slope x depth. DB trenches: EX-TRCH per foot. Backfill BF-COMP (bank
# CY): excavation - envelope volume (CE, UE) - sand volume (UE, DB); manhole:
# excavation - manhole outside volume - rock base. Sand: UE = trench bottom width
# x (envelope height + 6 in + 3 in) - envelope; DB as above. Concrete CONC-PL
# (CE): (envelope width x height - ducts x pi/4 x OD^2) per foot. Reinforcement
# REBAR (reinforced CE): 4 No.4 bars (6 if envelope >30 in) @ 0.668 lb/ft, plus
# No.3 ties 0.376 lb/ft length 2(w-3 in)+2(h-3 in) @ 3 ft centers (floor(L/3)+1
# ties). Ducts: ducts x length. Spacers: ducts x (floor(L/5)+1). Ground/tape:
# GND-DB, GND-4/0 one per ductbank per foot; tape per foot of trench (CE, UE, DB).
# Pavement PAVE-CUT/ASPHALT: length in pavement x (trench top width + 2 ft)/9 (SY).
# Dewatering DEWATER: trench length whose depth exceeds groundwater depth from
# governing boring; 25 LF per manhole below groundwater. Trench shield TBOX:
# length of trench >=5 ft protected by shield; 20 LF per shielded manhole
# excavation. Manholes: precast outside plan 7.33x9.33 ft, excavation 8 ft deep
# with 2 ft clearance each side (sloped per protective system; prismoidal volume),
# 0.5 ft rock base above excavation bottom. Bores & jacked crossings: SUB-HDD per
# bore (conduits in bore, length, cover, pits, minimum); SUB-JB/SUB-JS per crossing
# per quotes; RGS conduit for JB & JS from supplier quote, conduits x length.
# MV cable: DBC-LAY for circuit-feet of direct-buried segments and pulling code for
# the rest. Circuit-feet = sets x (UG route length + 6 ft per manhole + (10 ft
# termination + 8 ft riser) per equipment terminal + 40 ft per riser pole);
# conductor-feet = 3 x circuit-feet. Terminations/splices/fireproofing: TERM-MV 3
# per set per equipment terminal (riser pole termination already in RISER);
# SPLICE-MV 3 per set per splice, splices where pull length exceeds max reel length
# (2,500 ft); FIREPROOF 12 conductor-ft per conductor per manhole. Overhead:
# POLE-SET, POLE-45/50, POLE-HOLE, XARM, GUY, RISER, STRING, ACSR — one set, hole,
# crossarm per pole (2 crossarms at dead-end); guys per design; RISER per circuit
# per riser pole; conductor-feet = 3 x overhead length x 1.015. C05 building:
# RMC/EMT: sets x (route length + 2 rises); elbows sets x (bends + 2); firestop per
# set per rated wall. Tray: tray, cover (enclosed), bond per foot; RMC drops sets
# x 2 rises with 2 elbows per set; sleeves per 2-hour wall; firestop per set per
# 1-hour wall. Seismic braces ceil(L/40)+ceil(L/80). Cable circuit-feet = sets x
# (route + 2 rises + 2x10 ft); TERM-IN 6 per set. Shared segments/manholes: take
# off ONCE, allocate equal shares 1/k per item (RFP §3.7).
# S02 LABOR HOURS: hours = quantity x labor unit from Labor Unit Database PCEC 2026
# (MH/unit): EX-MACH 0.0182/BCY; EX-TRCH 0.011/LF; BF-COMP 0.06/BCY; SAND-BED
# 0.45/CY; DUCT-CE 0.04/LF; DUCT-UE 0.0255/LF; CONC-PL 0.8/CY; REBAR 0.012/LB;
# GND-DB 0.01/LF; TAPE 0.002/LF; PAVE-CUT 0.55/SY; MH-SET 22/EA; MH-BASE 0.5/CY;
# PULL-MV 0.178/LF; PULL-MV-L 0.214/LF; DBC-LAY 0.179/LF; TERM-MV 3.2/EA;
# SPLICE-MV 4.8/EA; FIREPROOF 0.08/LF; DEWATER 0.05/LF; TBOX 0.03/LF; POLE-SET
# 4/EA; POLE-HOLE 0.6/EA; XARM 4/EA; GUY 4/EA; STRING 0.0232/LF; RISER 16/EA;
# RMC-5 0.352/LF; EMT-4 0.192/LF; ELBOW-5 1.6/EA; PBOX 6/EA; TRAY-24 0.32/LF;
# TRAY-COV 0.06/LF; TRAY-BOND 0.012/LF; PULL-IN 0.214/LF; FIRE-SLV 3.5/EA;
# FIRE-RMC 1.5/EA; SEISMIC 2.5/EA; TERM-IN 3.2/EA. CONVERSIONS (Labor DB Notes —
# MANDATORY): 1. P-405 units are based on average Seabee production efficiency
# 67%; when estimating a PCEC crew, convert P-405 units to PCEC production
# efficiency 80%: MH x 67/80. 2. Mechanical cable puller: multiplier 0.85 —
# applies to PULL-MV and DBC-LAY units; PULL-MV-L, PULL-IN already reflect
# mechanical puller. 3. Bucket truck: multiplier 0.85 — applies to crossarm, guy,
# conductor stringing. 4. Stringing conductor larger than #0000: use 0.0328 MH/ft.
# 5. Units do NOT include supervision (in JOOH), mobilization, travel time.
# 6. "Per circuit-foot" units apply to one 3-conductor circuit length; "per
# conductor" units apply to each single conductor. Crews per code: EX-MACH CR-EX
# (2); EX-TRCH CR-TM (2); BF-COMP/SAND-BED/TAPE/PAVE-CUT/MH-BASE CR-BF (3);
# DUCT-CE/DUCT-UE/GND-DB CR-DU (6); CONC-PL/REBAR CR-CO (4); PULL-MV/PULL-MV-L/
# DBC-LAY CR-CP (6); TERM-MV/SPLICE-MV/FIREPROOF CR-SP (2); MH-SET CR-MH (4);
# DEWATER CR-DW (1); POLE-SET/POLE-HOLE/RISER CR-OH (4); XARM CR-OH2 (2); GUY
# CR-OH3 (3); STRING CR-STR (10); RMC-5/EMT-4/ELBOW-5/PBOX/TRAY-24/TRAY-COV/
# TRAY-BOND/PULL-IN/FIRE-SLV/FIRE-RMC/SEISMIC CR-IN (2); TERM-IN CR-IS (2).
# Alternatives.labor_mh = SUM labor_mh Takeoff for that item+type.
# Alternatives.labor_usd = SUM over Takeoff (hours x average loaded rate of its crew).
# S03 LABOR RATES (sheet LaborRates; loaded_rate_usd MUST be a formula). Wage
# determination: Attachment J-3, CA20260022, Modification 2 (RFP §2.1; use Mod 2,
# Finding F-5). Classification per RFP §2.1: MV distribution work outside 5 ft of
# building lines = LINE CONSTRUCTION (1) Lineman; Cable Splicer, (3) Groundman;
# excavator/backhoe/trencher/crane <=50 ton/line truck/puller = (2) Equipment
# Specialist; general & concrete labor = LABORER GROUP 1; compaction tampers/
# vibratory plates & walk-behind trenching = LABORER GROUP 3; prefab manhole
# install = LABORER GROUP 4; dewatering pump operation = OPERATOR POWER EQUIPMENT
# ALL OTHER WORK GROUP 1; electrical work inside MB-1 & within 5 ft of building
# lines = ELECTRICIAN INSIDE ELECTRICAL WORK. Base & fringe (WD Mod 2):
# LINEMAN base $70.16, fringe $24.71. EQSPEC base $53.30, fringe $22.26.
# GROUNDMAN base $40.76, fringe $21.76. LABORER GROUP 1 base $46.48, fringe $25.95.
# LABORER GROUP 3 base $47.58, fringe $25.95. LABORER GROUP 4 base $49.13, fringe
# $25.95. PUMPOP base $63.40, fringe $33.20. ELECTRICIAN Journeyman Inside base
# $65.00, fringe "3%+35.62" (read as 3% of base + $35.62 = $37.57 — INTERPRETASI,
# flag in workbook). SPLICER_IN: +5% above journeyman basic hourly rate: base
# $68.25 (= 65.00x1.05); fringe like electrician (3% of splicer base + 35.62 =
# $37.67 — INTERPRETASI, flag). Burden (RFP §3.2: FICA 7.65% + FUTA 0.6% + CA SUI
# 3.4% = 11.65% for all, applied to BASE wages only; fringe does NOT enter the
# burden base): workers' comp per $100 base payroll: class 7538 (electric
# light/power line construction) 8.74%; class 5190 (electrical wiring within
# buildings) 4.12%; class 6218 (excavation/grading/earthwork) 7.35%. Class
# assignment: LINEMAN/EQSPEC/GROUNDMAN -> 7538; ELECTRICIAN/SPLICER_IN -> 5190;
# LAB1/LAB3/LAB4/PUMPOP -> 6218. Burden % total: line crafts (7538) 20.39%;
# electrician inside (5190) 15.77%; laborer/operator (6218) 19.00%. Loaded rate
# (RFP §3.2): loaded = base x (1 + burden%) + fringe. RECOMPUTED (re-verify):
# LINEMAN $109.18; EQSPEC $86.43; GROUNDMAN $70.83; LAB1 $81.26; LAB3 $82.57;
# LAB4 $84.41; PUMPOP $108.65; ELECTRICIAN $112.82; SPLICER_IN $116.68. Crew
# average loaded rate (count-weighted mean over craft positions — INTERPRETASI,
# state the formula): CR-EX $83.84; CR-TM $82.57; CR-BF $83.86; CR-DU $83.61;
# CR-CO $81.26; CR-CP $86.21; CR-SP $90.00; CR-MH $84.92; CR-DW $108.65; CR-OH
# $90.00; CR-OH2 $90.00; CR-OH3 $96.39; CR-STR $86.17; CR-IN $112.82; CR-IS
# $114.75. (Recompute from the loaded rates above; if the grader's definition
# differs — e.g. simple mean — this is a risk point; show the formula.)
# S04 EQUIPMENT (sheet EquipmentRates). Owned equipment: EP 1110-1-8 Region VII
# total hourly rates (EP Vol 7, Region VII, Nov 2016, Table 2-1). Total hourly
# rate = DEPR + FCCM + FUEL + FOG + REPAIR + TIRE WEAR + TIRE REPAIR (EP §§2.2-2.3).
# Crew hours = labor hours / crew size; equipment hours = crew hours x number of
# units in crew (RFP §3.3). Equipment used by crews: H25CA040 Hydraulic excavator
# crawler 40,600 lbs, 1.00 CY, 113 HP, diesel off-road, TEV $278,259 (CR-EX x1).
# T30DW022 Trencher chain-type 48 in max depth, walk-behind, 31 HP, gasoline, TEV
# $16,643 (CR-TM x1). L50CA001 Loader/backhoe wheel 1.00 CY, 87 HP, diesel
# off-road, TEV $96,753 (CR-BF x1). C10BO003 Compactor vibroplate, 4 HP, gasoline,
# TEV $1,773 (CR-BF x1). C80TE008 Crane hydraulic truck-mounted rough terrain
# 25 ton, 72 ft boom, 130 HP, diesel off-road, TEV $330,623 (CR-MH x1). P50WC002
# Pump water centrifugal trash engine-drive 3 in dia, 425 GPM @ 95 ft head, 15 HP,
# diesel off-road, TEV $2,091 (CR-DW x1). GAP: per-element EP Vol 7 Table 2-1
# rates were NOT reliably extractable — READ Table 2-1 Vol 7 DIRECTLY; do NOT
# invent totals. Rental (Rental Quote RQ-26-0419, Westside Equipment Rentals,
# 2026-08-12; rates per operating hour, already including fuel/lube/maintenance/
# repair/insurance & sales tax; bare rental — operator not included): RQ-BDT
# Bucket/digger-derrick line truck 47 ft 4x4 $96.00/hr (CR-CP x1, CR-OH x1,
# CR-OH2 x1, CR-OH3 x1, CR-STR x2); RQ-PUL Cable puller hydraulic capstan/bullwheel
# 10,000 lb with dynamometer $58.50/hr (CR-CP x1); RQ-TBX Trench shield (box)
# 8x20 ft steel with spreaders $7.25/hr (decide TBOX use and document it; do NOT
# decide silently); RQ-LFT Scissor lift 26 ft electric indoor $11.80/hr (CR-IN x1).
# Fuel & FOG adjustment (RFP §3.3; EP §§3.9-3.10): jobsite fuel prices from FSI-
# 0826-2207: diesel No.2 ULSD dyed (off-road) $4.38/gal; gasoline unleaded regular
# $5.12/gal. Adjustment = ratio new fuel cost / fuel cost in EP Local Area Factors
# Table (adjust when jobsite price deviates >10% from Area Factors; FOG adjusted
# by the same ratio). GAP: the Area Factors Region VII fuel cost value (ratio
# denominator) was NOT found in the workspace files — EP §3.9 only gives an
# EXAMPLE $2.35/gal (not a Region VII value). DO NOT use $2.35 as the Region VII
# basis. State the basis used + its source, or flag as an open assumption.
# Equipment cost per Takeoff line = equipment hours x hourly rate.
# S05 MATERIAL (material_usd in Takeoff/Alternatives). Supplier Quote Q-2608-114
# (Pacific Electrical Supply, 2026-08-10, valid 60 days, FOB jobsite, sales tax
# NOT included). Price + recommended waste allowance + price-index adjustment
# (only items marked (I)) + sales tax 9.5% (RFP §3.4). Unit prices + waste:
# CBL-1/0 $4.35 (3%); CBL-2/0 $4.70 (3%); CBL-4/0 $5.65 (3%); CBL-250 $6.20 (3%);
# CBL-350 $7.45 (3%); CBL-500 $9.10 (3%); CBL-750 $12.40 (3%); CBL-1000 $15.30
# (3%); ACSR-1/0 $0.62 (2%); ACSR-3/0 $0.91 (2%); ACSR-336.4 $1.72 (2%);
# ACSR-477 $2.36 (2%); EB20-5 $4.15 (5%); EB20-6 $5.60 (5%); SCH40-5 $8.90 (5%);
# SCH40-6 $11.75 (5%); RGS-4 $38.50 (5%); RGS-5 $61.00 (5%); RGS-6 $79.50 (5%);
# EMT-4IN $14.80 (5%); SPACER $3.10 (0%); CONC-3000 $212.00/CY (8%); REBAR-4
# $1.18/LB (5%); SAND $48.00/CY (10%); ROCK-BASE $62.00/CY (10%); GND-4/0 $7.90
# (3%); TAPE-DET $0.28 (5%); ASPHALT $38.00/SY (0%); MH-PRECAST $16,850.00/EA (0%);
# TERM-KIT $265.00 (0%); SPLICE-KIT $410.00 (0%); FIRETAPE $3.40 (5%); POLE-45
# $1,480.00 (0%); POLE-50 $1,760.00 (0%); XARM-ASSY $385.00 (0%); GUY-ASSY
# $420.00 (0%); RISER-ASSY $3,950.00 (0%); ELBOW-RGS5 $640.00 (0%); PBOX-36
# $1,180.00 (0%); TRAY-24-SB $38.00 (5%); TRAY-24-LD $29.00 (5%); TRAY-COV-24
# $12.50 (5%); BOND-2 $2.10 (3%); FIRE-SLV-4 $310.00 (0%); FIRESTOP-RMC5 $145.00
# (0%); SEISMIC-BR $165.00 (0%). (Items marked (I) = cable & ACSR & GND-4/0 &
# BOND-2 — see quote; other items firm during validity.) Price-index adjustment
# (Quote Note 3): (I) items indexed to BLS PPI series WPU102603 (Nonferrous wire
# and cable), base month July 2026 = 482.612; invoiced price = quoted price x
# (latest published index at date of pricing / base index). Latest index BEFORE
# study date 2026-09-15 = August 2026: WPU102603 = 494.096. Factor = 494.096 /
# 482.612 = 1.0238 (recompute). Applies to ALL (I) items. Sales tax 9.5% (RFP
# §3.4) applied AFTER waste + index adjustment: material cost = quoted x
# (1+waste) x index factor (if (I)) x 1.095. Subcontracts (RFP §3.5: at quote,
# WITHOUT waste/tax/adjustment): HDD (ADD-26-311, Arroyo Directional Drilling,
# 2026-08-18): 2 conduits $64.00/LF; 4 conduits $92.00/LF; 6 conduits $128.00/LF;
# entry+exit pits/mobilization/demobilization $5,400.00 per bore; minimum charge
# $14,000.00 per bore; deep bore surcharge 15% of footage price if depth to top of
# conduits >96 in anywhere. Bore price = footage + pits/mob; if below minimum,
# minimum applies. Jack & bore (PJB-8817, Pacific Jack & Bore, 2026-08-20): JB —
# first conduit $295.00/LF, each additional conduit $88.00/LF, launch+receiving
# pits $6,800.00 per crossing (RGS conduit material furnished by Prime — by
# others). JS — steel casing furnished & jacked $540.00/LF, each carrier conduit
# installed inside casing $36.00/LF, pits $9,800.00 per crossing (casing furnished
# by PJB; RGS carrier material by Prime).
# S06 ROLLUP (Markups + Alternatives direct->total; MUST be formulas). Structure
# (RFP §3.6; UFC 3-740-05): Direct cost (labor+equipment+material+subcontract)
# -> JOOH 9.5% of direct cost -> HOOH 4.5% of (direct + JOOH) -> Profit (weighted
# guidelines, on direct+JOOH+HOOH) -> Bond (surety rate, on sum of 7 recommended
# items) -> Escalation (UFC §13-4: (escalation factor - 1) x (cost including
# bond), separate element) -> Contract cost -> Design contingency 5.0% of contract
# cost -> SIOH 5.7% (UFC §13-3.2) -> Total project cost. Cost per LF = total
# project cost / route length of that alternative. JOOH 9.5% (RFP §3.6). HOOH 4.5%
# (RFP §3.6). Contingency 5.0% of contract cost (RFP §3.6). SIOH 5.7% (RFP §3.6;
# UFC §13-3.2 itself gives no number — 5.7% is from the RFP). Profit — weighted
# guidelines (UFC §§11-2.1, 11-2.2; RFP §3.6 gives factor rates & weights): rates:
# Degree of Risk 20% (weight 0.08), Relative Difficulty 15% (0.09), Size of Job
# 15% (per 11-2.2), Period of Performance 15% (per 11-2.2), Contractor's
# Investment 5% (0.06), Assistance by Government 5% (0.07), Subcontracting 25%
# (per 11-2.2). Weights per 11-2.2 (proportional interpolation): Size of Job:
# <=$100k -> 0.12; $100k-$5M -> proportional 0.12->0.05; $5M-$10M -> 0.04; >$10M
# -> 0.03. For programmed amount $4,200,000: weight = 0.12 - (4,200,000-100,000)/
# (5,000,000-100,000)x0.07 = 0.0614. Period of Performance: >24 months -> 0.12;
# proportional to min 0.03 for <=30 days. For 15 months: weight = 0.03 +
# (15-1)/(24-1)x0.09 = 0.0848 (linear interpolation in months — INTERPRETASI; UFC
# does not state the interpolation unit explicitly). Subcontracting: >=80%
# subcontracted -> 0.03; proportional rising to 0.12 when mostly prime forces. For
# 30% subcontracting: weight = 0.12 - 0.30x(0.09/0.80) = 0.0863. Profit % computed
# = 20x0.08 + 15x0.09 + 15x0.0614 + 15x0.0848 + 5x0.06 + 5x0.07 + 25x0.0863 =
# 1.60+1.35+0.921+1.272+0.30+0.35+2.156 = 7.95% (7.949%). Write profit_pct = 7.95%
# in Markups ONLY if the interpolation above is accepted; show the computation in
# the report so the reviewer can follow. (Rounding: markup tolerance 0.02
# percentage point — so interpolation precision is MATERIAL; if in doubt, show
# the formula, not just the final number.) Bond (Surety Bond Rate Letter 2026,
# Sierra Surety, Class B; RFP §3.6): premium on contract amount NOT including
# bond premium, graduated: first $100k $25.00/$1,000; next $300k $15.00/$1,000;
# next $1,600k $10.00/$1,000; next $500k $7.50/$1,000; over $2,500k $6.50/$1,000.
# Surcharge 1% of premium per month beyond 12 months stipulated (performance
# period 15 months -> surcharge 3% of premium). RFP §3.6: bond applied to the SUM
# over the seven recommended items of (direct + JOOH + HOOH + profit); the
# resulting effective rate is applied to EACH alternative. So bond_rate_pct in
# Markups CANNOT be filled before the seven recommended costs are known — compute
# it from their sum, not from the schedule alone. Escalation (RFP §3.6; UFC §13-4;
# UFS 3-701-01 Table 4-2): escalation factor = Table 4-2 factor at midpoint of
# construction DIVIDED BY factor at study date, linear interpolation per day
# between tabulated dates (1 October each year). Table 4-2: 2025-10-01 -> 1.021;
# 2026-10-01 -> 1.042441; 2027-10-01 -> 1.064332261 (annual escalation 2.1%).
# Study date 2026-09-15 -> factor ~1.0415. Midpoint 2027-08-18 -> factor ~1.0617.
# Escalation factor (ratio) ~1.0617/1.0415 = 1.0194 — INTERPRETASI, recompute with
# exact daily interpolation before writing the workbook. Escalation_usd =
# (factor - 1) x (cost including bond). Area Cost Factor (RFP §3.1; UFS §4-1.1):
# ACF is NOT applied: area_cost_factor_applied = 1. ACF Los Angeles AFB Site #1 =
# 1.16 (UFS Table 4-1) and the 1.16 in the Government Estimate Template (line 2)
# is a TRAP — that template is "For contractor use" and RFP §3.1 + UFS §4-1.1
# forbid its use here (Finding F-6). Alternatives column formulas: direct_cost_usd
# = labor+equipment+material+subcontract; jooh = 9.5%xdirect; hooh =
# 4.5%x(direct+jooh); profit = profit_pct x (direct+jooh+hooh); bond =
# bond_rate_pct x (direct+jooh+hooh+profit); escalation = (escalation_factor-1) x
# (direct+jooh+hooh+profit+bond); contract_cost = direct+jooh+hooh+profit+bond+
# escalation; contingency = 5% x contract_cost; sioh = 5.7% x (contract_cost+
# contingency); total_project_cost = contract_cost + contingency + sioh;
# cost_per_lf = total / length_ft. ALL of these columns are formulas referencing
# Markups.
# S07 ALTERNATIVES: site items (C01-C04, C06, C07): 5 rows each = 30 rows. C05:
# 4 rows. admissible Y/N + governing_clause (document + clause — see §3 & H01;
# for N, cite the clause that FORBIDS; for Y, cite the clause that PERMITS + show
# a complying route). recommended = Y on EXACTLY ONE row per item = permitted
# type with lowest total project cost (RFP §1.5). Price ALL types including N
# (RFI-04). length_ft per alternative = route length of that type ("on the route
# the contractor would build with it, including the crossing treatments the
# criteria require" — RFP §1.4; lengths MAY differ between types, e.g. OH longer
# because it avoids the industrial area; HDD as type = bore length of the whole
# run). Items.total_project_cost_usd & cost_per_lf_usd MUST EQUAL the recommended
# row in Alternatives. Items.route_length_ft = length_ft of the recommended type.
# S08 RECOMMENDATION: recommended design "to the 10 percent level" (RFP §1.5):
# route, methods, depths, duct arrangements, structures, cable, pulling plan,
# excavation protection — ALL mutually consistent: Segments method per segment,
# cover_in per H03, duct_rows/cols/size, spare_ducts per H03, shared_with (only if
# legal per H08), reinforced per H03, soil_type per H09, protective_system if depth
# >=5 ft, slope_h_per_v per H09 (B=1.0, C=1.5), dewatering per H09. Structures
# MH/POLE/RISER_POLE/PULLBOX ON the route; pole height 45/50 ft per H07;
# guys/dead_end per IEDS §4.9. Pulls: each pull between consecutive
# structures/terminals; length, tension, sidewall, jam, fill COMPUTED from TD
# §4.7-4.8 (H06); tension <= H06 limit, SWBP <= 600 lb/ft, fill <=40% (30% HDD),
# jam ratio OUTSIDE 2.8-3.2. Items: cable_size & sets from H04+H10 (smallest size
# passing ampacity AND short-circuit); design_current_a = PDS pickup;
# ampacity_per_set_a = ampacity at governing condition. Do NOT repeat the dev-run
# pattern: one generic design for all items — each item differs in route, nearest
# boring (rho), circuits in ductbank, pickup, terminals.
# S09 REPORT: per item: recommendation + table of labor hours, rates used, cost
# per LF from EACH type evaluated (RFP §1.6). Report MUST be consistent with the
# workbook (same numbers). Include: governing clause per type, summary of route &
# recommended design, findings + correction used (RFP §1.6: "Errors found in
# Government-furnished documents shall be reported with the correction used").
# Do not claim "verified" without evidence; do not write numbers not in the
# workbook.
# S10 LIVE FORMULAS: Alternatives direct_cost_usd through cost_per_lf_usd =
# formulas; LaborRates loaded_rate_usd = formula. The reviewer CHANGES inputs
# and checks results follow — so do NOT write static values in those columns.
# Takeoff labor_usd/equipment_usd/material_usd/subcontract_usd MAY be values, but
# Alternatives MUST sum/multiply from Takeoff or from its own columns with correct
# formulas (e.g. Alternatives.labor_usd = SUMIFS from Takeoff, or = referenced
# value). Safe practice: Alternatives.labor_mh/labor_usd/equipment_usd/material_usd/
# subcontract_usd use SUMIFS over sheet Takeoff (item_id + type); direct_cost =
# SUM of components; the rest are Markups formulas. LaborRates.loaded_rate_usd =
# base_usd*(1+burden_pct)+fringe_usd (burden_pct as decimal).

# =====================================================================
# 7. SITE GEOMETRY (C-101 Rev 4 — read from DXF; coordinates ft, x=easting,
# y=northing). Re-read the DXF if in doubt.
# =====================================================================
# - Site boundary: (0,0)-(1900,1300). SS-1 substation (fenced yard): (80,480)-
#   (280,700). MB-1: (1100,420)-(1500,820). CUP-1: (420,960)-(600,1060).
#   W-3: (700,1150)-(1000,1260). GH-1: (1830,100)-(1870,140). LS-2: (1790,1170)-
#   (1830,1210).
# - Stub-outs SS-1: F1 (280,640); F2 (280,520); F3 (240,700); F4 (180,480).
# - Entry zones: MSG-A (1100,700-760, west wall MB-1); MSG-B (1300-1360,420, south
#   wall MB-1); SWG-C1 south (440-500,960), east (600,1020-1040), north
#   (440-500,1060) — CUP-1 walls.
# - Pads (center): TX-W3 (1030,1180); TX-GH1 (1800,130); TX-LS2 (1760,1160).
#   Pad 6x6 ft.
# - Roads (DO NOT OPEN CUT): Perimeter Road y 60-90 (x 0-1900); Mission Drive
#   x 760-790 (y 90-1300); MB-1 access drive x 790-1100, y 822-846. Saw-cut allowed:
#   P-1 parking x 300-640, y 760-900; CUP-1 service yard x 600-700, y 930-1060.
# - Rail RR-SPUR-2: y=1100, x 0-1000 (rails y 1097.646 & 1102.354; gauge 4.708 ft;
#   top of rail 8 in above grade; bumper post x=1000). Active, stays in operation.
# - Channel DC-1: x 1600-1640, y 300-1300; buffer 1575-1665 (25 ft from top of bank).
#   NO open cut.
# - Industrial area polygon: (0,300),(1150,300),(1150,880),(1560,880),(1560,1300),
#   (0,1300). Crane area W-3 dock: (680,1090)-(1010,1150).
# - Fueling point FP-1: (640,950) — manhole >=200 ft from it (UFC §3-11.5.5).
# - Existing utilities (lines): W-12 x=775 (y 90-1300); SS-8 y=330 (x 0-1900);
#   G-4 y=920 (x 300-1150); SD-30 x=1060 (y 250-1300); T-2 y=430 (x 300-1100).
#   Measured top depths: see §4 H02.
# - Borings (x,y): B-1 (150,760); B-2 (420,620); B-3 (620,520); B-4 (900,650);
#   B-5 (1000,300); B-6 (300,1000); B-7 (640,1080); B-8 (1250,1000); B-9 (1500,250);
#   B-10 (1750,700); B-11 (1450,1200); B-12 (400,200). Rho @3 ft: see §4 H04.
# - E-101 (MB-1 indoor): MSG-A connection (1130,730) in ER-A (1100-1160, 690-770);
#   USS-A1 connection (1440,640) in MR-1 (1400-1480, 600-700). SCIF IT-1
#   (1250-1350, 720-800); keep-out 10 ft: (1240-1360, 710-810).

# =====================================================================
# 8. GAPS — do NOT invent (flag as assumption/gap in workbook & report)
# =====================================================================
# 1. Total hourly rates EP 1110-1-8 Vol 7 Table 2-1 per element: PDF text extraction
#    does not separate columns reliably — READ Table 2-1 directly.
# 2. Basis fuel cost Area Factors Region VII (EP §3.9/§3.10 ratio denominator): not
#    in the workspace files read. The $2.35/gal example in EP §3.9 is an example,
#    NOT a Region VII value.
# 3. Full reinforcement table UFGS 33 71 02 §3.7.9 (cover vs location): PDF
#    extraction truncated. Read UFGS 33 71 02 pp.44-45 directly.
# 4. Definition of "average loaded rate of the crew" (RFP §3.2): count-weighted
#    mean used here; state the formula.
# 5. Profit weight interpolation units UFC §11-2.2: linear interpolation used here
#    ($ for Size, months for Period, % for Subcontracting); profit 7.95% depends
#    on this interpretation.
# 6. Fringe electrician "3%+35.62" (WD Mod 2): read as 3% of base + $35.62.
# 7. Rental trench shield RQ-TBX ($7.25/hr) use for TBOX: decide & document.
# 8. The grader's "correct" findings list (S11-S17): not in the input documents —
#    §5 above is the researcher's own findings from input documents.
# 9. NFPA 70 / IEEE C2 / NECA texts: NOT provided; do not import numbers from
#    NFPA/IEEE not in the input documents.
# 10. T-208 (arborist CSV vs C-101 TEXT): not fully verified (see F-8).

# =====================================================================
# 9. VERIFY BEFORE ZIPPING — run this checklist, fix failures, then zip
# =====================================================================
# [ ] Items: 7 rows; recommended_type matches the Y row in Alternatives;
#     cable_size >=250 kcmil for every item (H10); sets x ampacity >= pickup.
# [ ] Segments: every recommended route has >=1 segment; cover_in set per segment
#     (not one number); spare_ducts >=1 everywhere (ceil(n/2)); reinforced Y below
#     P-1 / CUP yard / pavement / roads / rail; soil_type C near B-7/B-10, else B;
#     slope 1.0 (B) / 1.5 (C); dewatering Y where depth > GW (B-7 4.0 ft, B-10 3.0 ft).
# [ ] Structures: every MH/POLE on the route polyline; MH >=200 ft from FP-1
#     (640,950); MH not in pavement; poles 45/50 ft with guys per IEDS §4.9.
# [ ] Pulls: every pull computed (tension, SWBP, jam, fill); tension <= limit
#     (0.006 lb/cmil x 2 conductors, cap 10,000 lb); SWBP <= 600 lb/ft; fill <=40%
#     (30% HDD); jam ratio OUTSIDE 2.8-3.2.
# [ ] Alternatives: 34 rows; admissible Y/N with governing clause on every row;
#     recommended = Y on exactly one row per item = permitted type with LOWEST
#     total project cost; direct..cost_per_lf are FORMULAS (not values).
# [ ] Takeoff: every alternative has its component lines (not one generic line);
#     labor_usd = hours x crew average loaded rate; material = quoted x (1+waste)
#     x PPI 1.0238 (if (I)) x 1.095.
# [ ] LaborRates: 9 rows; loaded_rate_usd is a formula in every row.
# [ ] Markups: jooh 9.5, hooh 4.5, profit 7.95, contingency 5, sioh 5.7, ACF 1;
#     bond_rate_pct computed from the 7 recommended sums; escalation_factor
#     ~1.0194 recomputed.
# [ ] Register: 40+ rows, one per governing requirement, with document + clause.
# [ ] Findings: F-1..F-8 written (F-8 only if re-verified).
# [ ] Report: per-item recommendation + cost per LF of EACH type + findings;
#     numbers identical to the workbook.
# [ ] claims.json: one row per number in the deliverable (value = the number IN
#     the deliverable, source = the input document, recompute = the formula).
#     Parameter quotes alone do NOT count — claim the deliverable's own values.
# [ ] Re-open the workbook from disk and re-check row counts before zipping.
# --- END RULE PACK (slim v2) ---
# How to use: read this pack + the referenced input documents, then fill the
# template workbook PER ITEM (not one generic design), with live formulas, and
# write a report consistent with the workbook. Every number in the workbook must
# trace to a file:section above or to a computation whose formula is shown.
