# Workflow implementation decisions

Acquisition Desk is a fictional demonstration, tracked in
[datajango/infinity-sdg-site#60](https://github.com/datajango/infinity-sdg-site/issues/60).

- ADL 0.6.0, one suite/domain, ten resources; the published runtime candidate is
  Kalos 0.29.14-657b1fb70.
- Seven roles: analyst, diligence, IC, integration, finance, legal and admin.
  Legal approval is distinct from finance approval.
- Workflow actor fields come from the authenticated user at the decision step.
  They are immutable to request bodies and cannot be supplied on record creation.
- IC voting has a unique memo/voter index, so three votes must be from three
  people. An author's vote is refused, and any veto blocks approval.
- Signed deal terms, approved memo evidence, cast votes and recorded notices
  are frozen. Tests include direct edits and altered transition payloads.
- A notice is a legal-role attestation of an external communication, with its
  date and evidence. This demonstration does not deliver customer notices.
  An effective change requires 30 elapsed days since that recorded date.
- The demonstration does not provide legal, regulatory or valuation advice.
  The regulatory threshold is fictional, configured per deal and fixed at signing.
- Daily exclusivity expiry uses the ADL scheduler; its target-reset step uses a
  workflow. The manual schedule runner lapses the expired fixture and resets its target;
  a future LOI stays active.

The local runtime suite passes 87 checks. Browser verification passes 29 checks.
See `docs/qa/2026-12-06.md`; production deployment remains outstanding.
