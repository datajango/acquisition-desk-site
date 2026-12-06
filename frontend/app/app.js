import {
  collections,
  esc,
  idOf,
  ref,
  money,
  label,
  signIn,
  currentSession,
  load,
  create,
  update,
  transition,
  history,
} from "/assets/api.js";
const $ = (s) => document.querySelector(s);
const accounts = {
  analyst1: "Analyst · Morgan",
  diligence1: "Diligence · Avery",
  diligence2: "Diligence · Robin",
  ic1: "IC · Ellis",
  ic2: "IC · Taylor",
  ic3: "IC · Jordan",
  ic4: "IC · Quinn",
  integration1: "Integration · Casey",
  integration2: "Integration · Riley",
  finance1: "Finance · Cameron",
  legal1: "Legal · Rowan",
  admin: "Administrator",
};
const views = {
  pipeline: [
    "Deal pipeline",
    "Follow a target from sourcing to close. Review the evidence before each decision.",
    "target",
  ],
  committee: [
    "Investment committee",
    "Three distinct approving voters. No author votes. Any veto stops approval.",
    "icmemo",
  ],
  integration: [
    "Integration cutovers",
    "Verify backups and rollback plans. A second person approves the cutover.",
    "integrationplan",
  ],
  pricing: [
    "Pricing & notice",
    "Record finance and legal decisions, customer treatment and 30 days of notice.",
    "pricingchange",
  ],
};
let db = {},
  view = "pipeline",
  selected = "",
  busy = false,
  pendingRoute = false,
  sequence = 0;
const rows = (t) => db[t] || [],
  find = (t, id) => rows(t).find((r) => r.id === idOf(id)),
  related = (t, key, id) => rows(t).filter((r) => idOf(r[key]) === id),
  targetName = (r) => find("target", r.target)?.name || "Unknown target";
const tag = (s) =>
  `<span class="tag ${["red_flag", "veto"].includes(s) ? "danger" : ["notified", "cutover_ready", "ic_review"].includes(s) ? "warning" : ""}">${esc(label(s))}</span>`;
const field = (name, title, value = "", type = "text") =>
  `<label>${esc(title)}<input name="${name}" type="${type}" value="${esc(value)}" ${type === "number" ? 'min="0" step="any"' : ""} required></label>`;
const textarea = (name, title, value = "") =>
  `<label>${esc(title)}<textarea name="${name}" required>${esc(value)}</textarea></label>`;
const checkbox = (name, title, value) =>
  `<label class="inline-label"><input type="checkbox" name="${name}" ${value ? "checked" : ""}>${esc(title)}</label>`;
const form = (t, id, a, title, fields = "", mode = "transition", hidden = "") =>
  `<form class="action-form" data-type="${t}" data-id="${id}" data-action="${a}" data-mode="${mode}">${hidden}${fields}<button class="${mode === "transition" ? "primary" : ""}" type="submit">${esc(title)}</button></form>`;
const hidden = (name, value) =>
  `<input type="hidden" name="${name}" value="${esc(value)}">`;
const pair = (a, b) =>
  `<div class="label-value"><span>${esc(a)}</span><strong>${esc(b)}</strong></div>`;
function feedback(text, error = false) {
  $("#feedback").textContent = text;
  $("#feedback").className = "status " + (error ? "error" : "success");
}
function card(t, r, title, body, bottom) {
  return `<button class="record-card ${r.id === selected ? "selected" : ""}" data-select="${r.id}" aria-pressed="${r.id === selected}">${tag(r.status || "integration")}<h2>${esc(title)}</h2><p>${esc(body)}</p><div class="record-bottom">${bottom}</div></button>`;
}
function render() {
  const [title, description, type] = views[view];
  $("#view-title").textContent = title;
  $("#view-description").textContent = description;
  $("#role-label").textContent =
    accounts[currentSession()?.username] || "Demonstration";
  document
    .querySelectorAll("[data-view]")
    .forEach((a) =>
      a.setAttribute(
        "aria-current",
        a.dataset.view === view ? "page" : "false",
      ),
    );
  const records = rows(type);
  if (!records.some((r) => r.id === selected)) selected = records[0]?.id || "";
  const counts =
    view === "pipeline"
      ? [
          ["Targets", records.length],
          [
            "Combined ARR",
            new Intl.NumberFormat("en-US", {
              style: "currency",
              currency: "USD",
              notation: "compact",
              maximumFractionDigits: 2,
            }).format(records.reduce((n, r) => n + Number(r.arr), 0)),
          ],
          ["Closed", records.filter((r) => r.status === "closed").length],
        ]
      : view === "committee"
        ? [
            ["Memos", records.length],
            [
              "Cast votes",
              rows("icvote").filter((r) => r.status === "cast").length,
            ],
            ["Approved", records.filter((r) => r.status === "approved").length],
          ]
        : view === "integration"
          ? [
              ["Plans", records.length],
              ["Workstreams", rows("workstream").length],
              [
                "Complete",
                rows("workstream").filter((r) => r.status === "done").length,
              ],
            ]
          : [
              ["Proposals", records.length],
              [
                "Notified",
                records.filter((r) => r.status === "notified").length,
              ],
              [
                "Effective",
                records.filter((r) => r.status === "effective").length,
              ],
            ];
  $("#metrics").innerHTML = counts
    .map(
      ([k, v]) =>
        `<div class="metric-card"><span>${esc(k)}</span><strong>${esc(v)}</strong></div>`,
    )
    .join("");
  $("#board").innerHTML =
    `<div class="board-grid">${records.map((r) => (view === "pipeline" ? card(type, r, r.name, `${label(r.category)} · ${r.owner}`, `<span>ARR ${money(r.arr)}</span><span>EV ${money(r.askingEv)} · ${Math.max(0, Math.floor((Date.now() - Date.parse(r.enteredAt)) / 86400000))}d in stage</span>`) : view === "committee" ? card(type, r, targetName(r), r.title, `<span>Mandate ${money(r.approvedMaxEv)}</span><span>${related("icvote", "memo", r.id).filter((v) => v.status === "cast").length} votes</span>`) : view === "integration" ? card(type, r, targetName(r), r.name, `<span>${esc(r.owner)}</span><span>${related("workstream", "plan", r.id).filter((w) => w.status === "done").length}/5 done</span>`) : card(type, r, targetName(r), r.title, `<span>+${esc(r.increasePercent)}%</span><span>${r.cutsFreeTier ? "Free-tier change" : "Paid plans"}</span>`))).join("")}</div>${records.length ? "" : '<p class="no-data">There are no records in this workspace yet.</p>'}`;
  if (view === "pipeline") {
    const cards = [...document.querySelectorAll("#board .record-card")];
    const container = $("#board .board-grid");
    container.className = "pipeline-stages";
    container.innerHTML = [
      "screening",
      "diligence",
      "ic_review",
      "approved",
      "loi",
      "signed",
      "closed",
      "passed",
      "sourced",
      "nda",
    ]
      .filter((status) => records.some((r) => r.status === status))
      .map(
        (status) =>
          `<section class="pipeline-stage"><h2>${esc(label(status))} <small>${records.filter((r) => r.status === status).length}</small></h2>${cards
            .filter(
              (card) =>
                records.find((r) => r.id === card.dataset.select)?.status ===
                status,
            )
            .map((card) => card.outerHTML)
            .join("")}</section>`,
      )
      .join("");
  }
  if (view === "pipeline")
    $("#board").insertAdjacentHTML(
      "beforeend",
      `<details class="panel" style="margin-top:20px"><summary>Source a fictional target</summary>${form("target", "", "", "Create target", field("code", "Unique code") + field("name", "Invented company name") + hidden("category", "devtools") + field("arr", "Annual recurring revenue", 0, "number") + field("askingEv", "Asking enterprise value", 0, "number") + field("owner", "Owner"), "create")}</details>`,
    );
  if (view === "pricing")
    $("#board").insertAdjacentHTML(
      "beforeend",
      `<details class="panel" style="margin-top:20px"><summary>Propose a pricing change</summary>${form(
        "pricingchange",
        "",
        "",
        "Create pricing proposal",
        '<label>Target<select name="target">' +
          rows("target")
            .map(
              (t) =>
                `<option value="${ref("target", t.id)}">${esc(t.name)}</option>`,
            )
            .join("") +
          "</select></label>" +
          field("title", "Proposal title") +
          field("increasePercent", "Increase percent", 0, "number") +
          checkbox("cutsFreeTier", "Reduces the free tier", false) +
          textarea("grandfatheringDecision", "Existing customer treatment") +
          field("effectiveAt", "Proposed effective date", "", "datetime-local"),
        "create",
      )}</details>`,
    );
  renderDetails();
}
function renderDetails() {
  const type = views[view][2],
    r = find(type, selected);
  if (!r) {
    $("#details").innerHTML = '<p class="empty">Select a record.</p>';
    return;
  }
  let content = `<p class="eyebrow">${esc(label(type))}</p><h2>${esc(r.name || r.title)}</h2>${tag(r.status || "active")}`;
  if (view === "pipeline") {
    content +=
      pair("Asking EV", money(r.askingEv)) +
      pair("Signed NDA", r.ndaSigned ? "Recorded" : "Required");
    const actions = {
      sourced: ["screen", "Start screening"],
      screening: ["recordnda", "Record signed NDA"],
      nda: ["startdiligence", "Start diligence"],
      diligence: ["requestic", "Request IC review"],
      ic_review: ["approvetarget", "Approve target"],
      approved: ["openloi", "Enter exclusivity"],
      loi: ["marksigned", "Mark signed deal"],
      signed: ["markclosed", "Mark closed deal"],
    };
    if (actions[r.status]) content += form(type, r.id, ...actions[r.status]);
    if (["screening", "diligence", "ic_review"].includes(r.status))
      content += form(type, r.id, "passtarget", "Pass on target");
    const items = related("diligenceitem", "target", r.id);
    content +=
      "<h3>Diligence evidence</h3>" +
      items
        .map(
          (d) =>
            `<div class="sub-record"><strong>${esc(label(d.stream))}</strong> ${tag(d.status)}<p>${esc(d.summary)}</p>${d.status === "open" ? form("diligenceitem", d.id, "clearitem", "Clear review") + form("diligenceitem", d.id, "raiseflag", "Raise red flag") : d.status === "red_flag" ? form("diligenceitem", d.id, "waiveflag", "Independently waive flag", textarea("justification", "Review justification")) : ""}</div>`,
        )
        .join("");
    if (["nda", "diligence"].includes(r.status))
      content += `<details><summary>Add diligence evidence</summary>${form("diligenceitem", "", "", "Create review", '<label>Stream<select name="stream">' + ["financial", "legal", "technical", "security", "product", "people"].map((s) => `<option>${s}</option>`).join("") + "</select></label>" + textarea("summary", "Evidence summary"), "create", hidden("target", ref("target", r.id)))}</details>`;
    if (r.status === "ic_review")
      content += form(
        "icmemo",
        "",
        "",
        "Draft IC memo",
        field("title", "Memo title", r.name + " investment review") +
          textarea("rationale", "Investment rationale") +
          field("approvedMaxEv", "Proposed mandate", r.askingEv, "number"),
        "create",
        hidden("target", ref("target", r.id)),
      );
    if (r.status === "approved")
      content += form(
        "loi",
        "",
        "",
        "Draft LOI",
        field("exclusivityEnds", "Exclusivity ends", "", "datetime-local") +
          textarea("terms", "Fictional agreement terms"),
        "create",
        hidden("target", ref("target", r.id)),
      );
    for (const l of related("loi", "target", r.id))
      content += `<div class="sub-record"><h3>Exclusivity</h3>${tag(l.status)}<p>Ends ${esc(new Date(l.exclusivityEnds).toLocaleDateString())}</p>${l.status === "draft" ? form("loi", l.id, "issueloi", "Issue LOI") : l.status === "active" ? form("loi", l.id, "lapseloi", "Check expiry as administrator") : ""}</div>`;
    const memo = related("icmemo", "target", r.id).find(
        (m) => m.status === "approved",
      ),
      loi = related("loi", "target", r.id).find((l) => l.status === "active");
    if (r.status === "loi" && memo && loi)
      content += form(
        "deal",
        "",
        "",
        "Draft deal",
        field("signedEv", "Signing EV", r.askingEv, "number") +
          field(
            "regulatoryThreshold",
            "Fictional clearance threshold",
            100000000,
            "number",
          ),
        "create",
        hidden("target", ref("target", r.id)) +
          hidden("memo", ref("icmemo", memo.id)) +
          hidden("loi", ref("loi", loi.id)),
      );
    for (const d of related("deal", "target", r.id))
      content += `<div class="sub-record"><h3>Deal ${money(d.signedEv)}</h3>${tag(d.status)}${d.status === "draft" ? form("deal", d.id, "signdeal", "Sign within mandate") : ["signed", "cleared"].includes(d.status) ? (d.status === "signed" ? form("deal", d.id, "recordclearance", "Record clearance", textarea("clearanceEvidence", "Clearance evidence")) : "") + form("deal", d.id, "closedeal", "Close deal") : form("integrationplan", "", "", "Create integration plan", field("name", "Plan name", r.name + " integration") + field("owner", "Owner"), "create", hidden("target", ref("target", r.id)) + hidden("deal", ref("deal", d.id)))}</div>`;
  } else if (view === "committee") {
    content +=
      pair("Maximum EV", money(r.approvedMaxEv)) + `<p>${esc(r.rationale)}</p>`;
    for (const v of related("icvote", "memo", r.id))
      content += `<div class="sub-record">${tag(v.status === "cast" ? v.decision : "draft")}<p>${esc(v.note)}</p><small>${v.voterId ? "Voter " + esc(v.voterId) : "Not cast"}</small>${v.status === "draft" ? form("icvote", v.id, "castvote", "Cast as selected IC member") : ""}</div>`;
    if (r.status === "draft")
      content += form("icmemo", r.id, "submitmemo", "Submit for voting");
    if (r.status === "voting")
      content +=
        form(
          "icvote",
          "",
          "",
          "Draft my vote",
          '<label>Decision<select name="decision"><option value="approve">Approve</option><option value="veto">Veto</option></select></label>' +
            textarea("note", "Review note"),
          "create",
          hidden("memo", ref("icmemo", r.id)),
        ) + form("icmemo", r.id, "approvememo", "Check quorum & approve");
  } else if (view === "integration") {
    content += pair("Owner", r.owner);
    for (const k of related("kpicheckpoint", "plan", r.id))
      content += `<div class="sub-record"><h3>90-day checkpoint</h3>${pair("Review date", k.reviewDate)}${pair("ARR", money(k.arr))}${pair("Retention", k.retentionPercent + "%")}<p>${esc(k.notes)}</p></div>`;
    for (const w of related("workstream", "plan", r.id)) {
      content += `<div class="sub-record"><h3>${esc(label(w.kind))}</h3>${tag(w.status)}<p>${esc(w.summary)}</p>${w.readyBy ? pair("Ready by", w.readyBy === currentSession()?.id ? "You · " + currentSession().username : w.readyBy) : ""}`;
      if (["planned", "in_progress", "cutover_ready"].includes(w.status))
        content += form(
          "workstream",
          w.id,
          "",
          "Save cutover evidence",
          checkbox("backupVerified", "Backup verified", w.backupVerified) +
            field("backupEvidence", "Backup evidence", w.backupEvidence) +
            textarea("rollbackPlan", "Rollback plan", w.rollbackPlan),
          "update",
        );
      const a = {
        planned: ["startwork", "Start work"],
        in_progress: ["markready", "Submit for independent review"],
        cutover_ready: ["cutover", "Approve & cut over"],
        cutover: ["completework", "Verify & complete"],
      }[w.status];
      if (a) content += form("workstream", w.id, ...a);
      if (w.status === "cutover")
        content += form(
          "workstream",
          w.id,
          "rollback",
          "Roll back",
          textarea("rollbackReason", "Rollback reason"),
        );
      content += "</div>";
    }
    content += `<details><summary>Add workstream</summary>${form("workstream", "", "", "Create workstream", '<label>Workstream<select name="kind">' + ["auth", "billing", "infra", "data", "support"].map((k) => `<option>${k}</option>`).join("") + "</select></label>" + textarea("summary", "Plan summary"), "create", hidden("plan", ref("integrationplan", r.id)))}</details>`;
  } else {
    const days = r.noticeSentAt
      ? Math.max(
          0,
          Math.floor((Date.now() - Date.parse(r.noticeSentAt)) / 86400000),
        )
      : 0;
    content +=
      pair("Price increase", r.increasePercent + "%") +
      pair("Cuts free tier", r.cutsFreeTier ? "Yes" : "No") +
      pair("Effective date", new Date(r.effectiveAt).toLocaleDateString()) +
      `<p class="notice-days">${days}<small> / 30 days</small></p><p class="muted">Elapsed since the recorded external notice. This demonstration does not send notices.</p>`;
    content +=
      pair("Finance review", r.financeBy ? "Recorded" : "Pending") +
      pair("Legal review", r.legalBy ? "Recorded" : "Pending") +
      `<p>${esc(r.grandfatheringDecision || "No grandfathering decision recorded.")}</p>`;
    if (r.status === "draft")
      content += form(
        "pricingchange",
        r.id,
        "financeapprove",
        "Finance approval",
      );
    if (r.status === "finance_approved")
      content += form("pricingchange", r.id, "legalapprove", "Legal approval");
    if (
      r.status === "approved" ||
      (r.status === "draft" &&
        Number(r.increasePercent) <= 20 &&
        !r.cutsFreeTier)
    )
      content += form(
        "pricingchange",
        r.id,
        "recordnotice",
        "Attest external notice",
        field("noticeSentAt", "Actual notice date", "", "datetime-local") +
          textarea("noticeEvidence", "Notice archive evidence"),
      );
    if (r.status === "notified")
      content += form(
        "pricingchange",
        r.id,
        "makeeffective",
        "Check notice & make effective",
      );
  }
  if (type !== "integrationplan")
    content += `<details class="history"><summary>Decision history</summary><div id="history-content">Loading recorded decisions…</div></details>`;
  $("#details").innerHTML = content;
  const revision = ++sequence;
  if (type !== "integrationplan")
    history(type, r.id)
      .then((data) => {
        if (revision === sequence && $("#history-content"))
          $("#history-content").innerHTML =
            `<pre>${esc(JSON.stringify(data, null, 2))}</pre>`;
      })
      .catch((error) => {
        if (revision === sequence && $("#history-content"))
          $("#history-content").textContent = error.message;
      });
}
async function refresh() {
  db = await load();
  render();
}
async function route() {
  if (busy) {
    pendingRoute = true;
    return;
  }
  busy = true;
  feedback("Loading the selected workspace…");
  try {
    const p = new URLSearchParams(location.hash.slice(1));
    view = views[p.get("view")] ? p.get("view") : "pipeline";
    if (p.get("record")) selected = p.get("record");
    const username = accounts[p.get("as")]
      ? p.get("as")
      : currentSession()?.username || "analyst1";
    if (currentSession()?.username !== username) await signIn(username);
    $("#role-select").value = username;
    await refresh();
    feedback("Live records loaded. Decisions are checked by the server.");
  } catch (error) {
    feedback(error.message, true);
  } finally {
    busy = false;
    if (pendingRoute) {
      pendingRoute = false;
      queueMicrotask(route);
    }
  }
}
$("#role-select").innerHTML = Object.entries(accounts)
  .map(([u, n]) => `<option value="${u}">${n}</option>`)
  .join("");
$("#role-select").addEventListener("change", () => {
  location.hash = new URLSearchParams({ view, as: $("#role-select").value });
});
$("#refresh").addEventListener("click", () =>
  refresh()
    .then(() => feedback("Live records refreshed."))
    .catch((e) => feedback(e.message, true)),
);
$("#board").addEventListener("click", (event) => {
  const button = event.target.closest("[data-select]");
  if (button) {
    selected = button.dataset.select;
    render();
  }
});
for (const [button, panel, cls] of [
  ["#nav-toggle", "#app-nav", "nav-hidden"],
  ["#details-toggle", "#details", "details-hidden"],
])
  $(button).addEventListener("click", () => {
    const hide = !$(panel).hidden;
    $(panel).hidden = hide;
    $(button).setAttribute("aria-expanded", String(!hide));
    $(".app-shell").classList.toggle(cls, hide);
  });
document.addEventListener("submit", async (event) => {
  const el = event.target;
  if (!el.matches(".action-form")) return;
  event.preventDefault();
  if (busy) return;
  busy = true;
  feedback("Checking this decision with the server…");
  const body = Object.fromEntries(new FormData(el));
  el.querySelectorAll("input[type=checkbox]").forEach(
    (input) => (body[input.name] = input.checked),
  );
  el.querySelectorAll("input[type=datetime-local]").forEach(
    (input) => (body[input.name] = new Date(input.value).toISOString()),
  );
  const buttons = [...document.querySelectorAll("button")];
  buttons.forEach((b) => (b.disabled = true));
  try {
    const { type, id, action, mode } = el.dataset;
    if (mode === "create") await create(type, body);
    else if (mode === "update") await update(type, id, body);
    else await transition(type, id, action, body);
    await refresh();
    feedback(
      "Saved. The server accepted the decision and the live records have been refreshed.",
    );
  } catch (error) {
    feedback(
      `${error.status || "Network"}${error.code ? " · " + error.code : ""}: ${error.message}`,
      true,
    );
  } finally {
    busy = false;
    buttons.forEach((b) => (b.disabled = false));
    if (pendingRoute) {
      pendingRoute = false;
      queueMicrotask(route);
    }
  }
});
window.addEventListener("hashchange", route);
route();
