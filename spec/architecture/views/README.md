# Architecture views (baseline B-01)

PNG exports of the diagrams in Sparx EA (`tilia_migration.qea`). Each image is registered in
`spec/manifest.yaml` under `supporting.architecture_views` with its viewpoint, the source diagram and its EA
diagram ID. The authoritative architecture remains the model in Sparx EA.

## Review before use

Every image starts as `status: "draft"`, `reviewed_by: null`. Before DESIGN_CONTRACT a team member compares
each image the slice uses against the model and checks that:

- the view name, element names, relationships and arrow directions are readable;
- the image matches the current model (re-export after any model change);
- IDs not visible in the image have a confirmed name→ID mapping (see `spec/drafts/model-element-inventory.yaml`).

Then set `reviewed_by` (name or team role) and `status: "approved"` in the manifest and record the date or commit
in the pull request. An image that changes must be reviewed again.

## Layout

| Folder | Contents | Used in SDD stage |
|---|---|---|
| `./` | Layered Viewpoint (EA 43) | all stages (links the layers) |
| `./` | Solution Concept Diagram (EA 14, package "Solution diagram") | 1 – solution boundary, main services, external systems |
| `motivation/` | Motivation diagrams, Requirements Realization | 1 – problem, goals, requirements |
| `strategy/` | Strategy views per outcome, Capability Map, Value Stream | 1–2 – context and value |
| `business/` | Organization, Business Process Cooperation AS-IS and TO-BE, Product | 1–2 – actors, processes, services |
| `application/` | Application Structure, Cooperation, Usage, Service Realization, Information Structure | 3 – components and services |
| `technology/` | Technology, Technology Usage | 5 – technology and deployment |
| `implementation-migration/` | Implementation and Migration Viewpoint | migration context, Plateaus, Gaps |

## AS-IS and TO-BE

| Layer | AS-IS | TO-BE |
|---|---|---|
| Business | `business/B-01-business-process-cooperation-as-is.png` – manual inquiry handling | `business/B-01-business-process-cooperation-to-be.png` |
| Application | none: the hotel uses no application for inquiry handling today; everything is manual (team statement, 2026-11-22). The empty EA diagram 49 "Application Structure Viewpoint - AS IS" reflects this. | `application/*` |
| Technology | none (follows from the empty AS-IS application layer) | `technology/*` |

These are the inputs for the later GAP analysis; the GAP analysis itself is not performed yet.

## Diagrams in the model that are not used

| EA ID | Diagram | Reason |
|---|---|---|
| 49 | Application Structure Viewpoint (As-is) | Intentionally empty – no AS-IS application exists (see above). |
| 15 | Technology | Early draft, superseded by Technology Viewpoint (EA 42). Dropped by the team. |
| 2 | Cenova ponuka | Sketch of today's manual handling; no architectural information. Dropped by the team. |
| 1 | Concept | Old reservation/payment concept – out of scope. |
| 9, 11 | Syncing reservations from Booking.com, Syncing payments from bank | Out of scope (team decision). |

Elements that appear only on these dropped diagrams are listed under `excluded_out_of_scope` in
`spec/drafts/model-element-inventory.yaml`. All other diagrams of the model are exported and registered.
