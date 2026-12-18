# Data contracts

## Design

Use examples/brief.json as a schema example. Numeric lengths in JSON are metres. The text editor accepts explicit m, cm, mm, ft, feet and in. The offline plot parser understands paired metric or foot dimensions. For every other length use a separate field. Counts mean totals for the entire house. Parking is zero or one car. The road is the lower local boundary. Left and right refer to a person looking into the plot from that road. Setbacks reduce the rectangular envelope on all four sides. The hall width and floor-to-floor height are explicit inputs. No setbacks or typical code values are inferred.

Gross zone area = buildable rectangle × floors. It includes circulation, outdoor zones and unassigned space. Utilisation is the area of assigned indoor rooms excluding hall and stair divided by gross zone area. It is not statutory coverage, FAR, FSI, carpet area or a compliance calculation. Side windows are opening counts, without solar, obstruction or airflow simulation. Street-facing bedroom count is only a privacy indicator.

## Measurement and rate files

Load a copy of examples/costing.blank.json using Add costing JSON. It applies only in the current session. The project saves a snapshot with the next export. Each measurements key contains a list of numeric rows. JARVIS multiplies the fields of each row and sums the products. Empty lists mean unknown. Omit Flooring, Doors or Windows to use concept-derived quantities. Explicit rows replace the concept values. A zero measurement is a deliberate exclusion.

| Key | Values per row in order | Result |
| --- | --- | --- |
| Excavation | length, width, depth | m³ |
| PCC, RCC, Masonry | net area, thickness | m³ |
| Reinforcement | total length, verified kg per metre | kg |
| Formwork | contact length, contact height | m² |
| Plaster | net area, face count | m² |
| Flooring, Waterproofing, Painting | net area | m² |
| Doors, Windows | count | each |
| Plumbing, Electrical | verified point count | points |

Each rates key uses the same work-item spelling. Provide an object with numeric material cost per unit, hours per unit, wage per hour, plus source and location text and date as YYYY-MM-DD. The exact field names are material, hours, wage, source, location and date. Use one consistent local currency throughout. No quotation or default price ships with the application.

The workbook also accepts manual edits in blue cells. The direct unit rate adds material cost per unit to hours per unit times wage. The summary splits labour hours, labour cost and material cost by trade. Review quantity precision before procurement. The template has no wastage, taxes, contingencies, indirect costs, currency conversion or physical procurement breakdown. Supply these separately where applicable. Excel recalculates formulas when opened.

## Structural staging

Use **Review STD** with a JSON copy of examples/structure.blank.json, independent of the active brief. A qualified structural engineer must provide the analytical geometry, material properties, support conditions, loading, combinations, units and applicability. Review the full text under Show Details before accepting. The writer creates only a new Review.std and criteria.json. A file with incomplete design information is input for further engineering work.

| Field | Format |
| --- | --- |
| units | Exactly m kN |
| nodes | Rows of node ID, X, Y, Z in metres, using STAAD axes |
| members | Rows of member ID, start node ID, end node ID |
| fixed | List of fully restrained node IDs. Leave empty for no supports. |
| cases | Rows of primary case ID and list of load rows. Each load row contains node ID, FX/FY/FZ/MX/MY/MZ and signed value in kN or kN·m. |
| combinations | Rows of combination ID and list of pairs of primary case ID and factor |
| materials | Optional rows of uppercase material label, elastic modulus in kN/m², Poisson ratio and weight density in kN/m³ |
| sections | Optional rows of member ID, local Y depth in metres, local Z width in metres and material label. Provide all members and materials together. |
| analysis | Optional Boolean. True requests a PERFORM ANALYSIS record and requires sections, fixed supports and loads. |

No automatically applied self-weight, combinations, sections or support defaults. This limited writer only represents rectangular prismatic members, isotropic materials, fixed supports and joint loads. The [Bentley example](https://docs.bentley.com/LiveContent/web/STAAD.Pro%20Help-v21/en/US-EXAMP14.html) is a syntax reference only. No example engineering values are copied into projects.

For an optional, unverified host run, inspect a fresh deck and open it in STAAD.Pro without any edits. Confirm the active model is exactly the reviewed file. Run `python main.py --analyze` using the same project directory. The CLI requires typed approval, checks the staged input against its JSON and refuses extra files, prior results and repeat runs. It writes a backup before requesting a visible AnalyzeEx run. Host-created sidecars may prevent the run. In that case use the native STAAD review workflow. The guard checks disk contents and cannot detect all unsaved changes in the host. Never use a production project for testing.

Review the native analysis log, warnings, stability, assumptions and load cases with a qualified engineer. No software return code certifies safety.
