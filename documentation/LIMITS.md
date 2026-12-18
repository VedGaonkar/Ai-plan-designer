# Limits and next development steps

## What to review before using an export

The geometry is a schematic partition of a rectangular envelope using two bays, a central hall and weighted room allocation. Both options share the program. A uses balanced bays. B changes bay width and room priority. This is a deterministic heuristic. It can reject feasible briefs or return unsuitable proportions. Extra area can be unassigned. Review room placement, access, wet service stacking and dimensions on each storey.

One to six total floors, one to eighteen bedrooms and bathrooms each, at most one car, and straight stair reservations are software limits. Counts are not per-floor. Parking, stairs, openings and room sizing use concept placeholders from house_design/layout.py. They are not code minima. The DXF uses nominal 0.9 m room door symbols and side windows up to 1.2 m. The hall entrance spans the hall. The parking zone reserves 5 m depth with a 2.5 m width fit check. The stair zone reserves up to 4.8 m depth. No structural values or market rates are supplied.

Wall lines have no thickness. There is no terrain, site survey, foundation, service coordination, true facade detailing, egress simulation or fire analysis. Stair markings in the DXF are symbolic. The elevation and section show massing. Dimension labels still need drafting review. Labels can collide at extreme scales. Natural-language changes regenerate the current brief into a separate file. The program cannot infer arbitrary revisions to third-party DWGs.

The Revit path produces a gross shell study. Template types, slab edges and levels can shift dimensions. Balcony, terrace and parking zones can be enclosed by the shell. Door and window types, roof, wall alignment, daylight, room enclosure, level constraints and schedules need coordination. A template-based stair experiment may fail or leave unusable access. Its rectangular slab cutout and rails do not resolve landings, fire separation, headroom or fall protection. Revit runtime testing is essential before relying on any model output.

Orientation, road description, occupancy, Vastu, rules and budget are recorded for human review. There is no automated jurisdiction lookup, compliance check, cost cap or structural design. For an Indian project obtain the applicable authority's current sanctioned development controls and a qualified architect's and structural engineer's determination of the relevant NBC provisions, IS standards and amendments. Verify local approvals, plot classification, survey, fire access, accessibility, parking, height, FAR, ground coverage, setbacks, soil conditions, materials and design loads before detailed design. JARVIS cannot declare compliance.

STAAD staging writes text input from a separate engineering brief. Direct modifications of existing analytical models are intentionally unavailable. This release does not use live OpenSTAAD geometry, load or property writes. The guarded solver and result reader depend on a host test. Never infer safety from an output code or force table.

## Roadmap in order

1. Commission host acceptance tests on the target licensed application builds. Compare Revit schedules against room boundaries, open every CAD sheet and reconcile STAAD unit and result vectors against a manually verified reference model.
2. Add project-specific Revit family selection, reliable room separation, wall assemblies, openings, stair landing controls, sheet layouts and host-side failure diagnostics.
3. Add room-by-room dimensions and constraints, surveyed plot polygons, orientation-aware alternatives and reviewed jurisdiction packs with revision dates. Require an explicit professional sign-off workflow.
4. Extend OpenSTAADpy with verified isolated-model transactions where supported, unit probes and engineer-approved library entries. Validate each feature on disposable files.
5. Add itemised material and labour resources, regional currencies, cost scenarios, local offline speech recognition, signed distribution and persistent multi-project indexing.
