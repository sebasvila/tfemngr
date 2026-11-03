# Topic and Thesis Related Policies

## Topic Lifecycle

Natural lifecycle states for a topic are:
- DRAFT: not published, editable
- OPEN:  published, not editable, can get student requests
- ASSIGNED: assigned to one of the requesting students

This is the graph:

DRAFT -> OPEN -> ASSIGNED
           +-> DRAFT

- Going from DRAFT to OPEN requires:
  - All grades to which the topic is ofered are enabled.


### Degree Topics State Graph with Confidentiality

- In case a degree topic asks for status of confidentiality, an
  intemediate gate befor being OPEN is provided. Vice-dean must check
  satifaction of confidentiality requirements and approve this.

This is the graph:

DRAFT -> OPEN -> ASSIGNED
 |         +-> DRAFT
 +-> CONFIDENTIALITY_APROVAL -> OPEN
         +-> DRAFT

## Degree Thesis State Graph

- Once a topic is ASSIGNED, a new thesis object is created by
  snapshotting topic data. New thesis is in DRAFT state.
- Because topic data could hold an explicit approval, the new thesis
  must exhibit the same data as the source topic.
- Student and advisor/tutor must explicitly agree on this thesis,
  after which it reaches AGREED state.
- AGREED thesis must be inscribed in the registrar system. This is
  done through the registrar bridge.
- Theses confirmed as registered by the registrar reach the INSCRIBED
  state.

The (partial) state graph is:

DRAFT -> AGREED -> INSCRIBED
