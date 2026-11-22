# Open questions (draft)

Stage 1 requires open questions with an assigned owner.
A question that changes the meaning of a Requirement blocks the related gate.

| ID | Question | Affects | Blocks | Owner | Status |
|---|---|---|---|---|---|
| OQ-001 | Which end-to-end slice does the SDD package cover? → All three, one after another: (1) rule management – create and maintain the source of truth (rules, prices, hotel information), (2) inquiry answering using that source of truth, (3) monitoring. Recorded in manifest `specification.slice` / `slice_order`. | manifest | – | Rene Revay | decided |
| OQ-003 | Solution Concept Diagram had no explicit solution boundary. → Grouping "Tilia Email Assistant" added; actors, outcomes and external services are outside. | `B-01-solution-concept.png` | – | Rene Revay | closed |
| OQ-005 | "Inquiry Service Monitoring Application" appeared twice in the Solution Concept Diagram. → Removed from the diagram. | `B-01-solution-concept.png` | – | Rene Revay | closed |
| OQ-006 | The Solution Concept Diagram was named "Layered Viewpoint" in EA. → Renamed to "Solution Concept Diagram" and re-exported. | `B-01-solution-concept.png` | – | Rene Revay | closed |
| OQ-007 | The model contained no Work Package elements. → Three Work Packages (one per slice) added to the Implementation and Migration Viewpoint, realizing the existing Deliverables, ordered by triggering; recorded in `implementation-context.yaml`. | `implementation-context.yaml` | – | Rene Revay | closed |
| OQ-008 | The application service "Core system monitoring service" was briefly renamed to the business service's name. → Renamed back. | – | – | Rene Revay | closed |
