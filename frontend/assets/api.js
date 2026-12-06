export const collections = {
  target: "targets",
  diligenceitem: "diligence-items",
  icmemo: "ic-memos",
  icvote: "ic-votes",
  loi: "lois",
  deal: "deals",
  integrationplan: "integration-plans",
  workstream: "workstreams",
  pricingchange: "pricing-changes",
  kpicheckpoint: "kpi-checkpoints",
};
export const idOf = (value) =>
  String(value || "")
    .split(":")
    .pop();
export const ref = (type, id) => `adl.acquisition.acquisition.${type}:${id}`;
export const esc = (value) =>
  String(value ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
export const money = (value) =>
  new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }).format(Number(value || 0));
export const label = (value) => String(value || "").replaceAll("_", " ");
const key = "acquisition-desk-session";
let session;
try {
  session = JSON.parse(sessionStorage.getItem(key) || "null");
} catch {
  session = null;
}
export function currentSession() {
  return session;
}
export async function request(method, path, body) {
  const headers = { "Content-Type": "application/json" };
  if (session) headers.Authorization = `Bearer ${session.token}`;
  let response, envelope;
  try {
    response = await fetch(path, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    envelope = await response.json();
  } catch {
    throw new Error(
      "The demonstration server could not be reached. Please try again.",
    );
  }
  if (!response.ok) {
    const error = new Error(
      envelope.error_message || `Request refused (${response.status})`,
    );
    error.status = response.status;
    error.code = envelope.error_code;
    error.rule = envelope.data?.rule;
    throw error;
  }
  return envelope.data;
}
export async function signIn(username) {
  session = null;
  sessionStorage.removeItem(key);
  const data = await request("POST", "/api/v1/auth/login", {
    username,
    password: "Demo123!",
  });
  session = { token: data.access_token, username };
  try {
    const me = await request("GET", "/api/v1/auth/me");
    session = { ...session, id: me.id, roles: me.roles || [] };
    sessionStorage.setItem(key, JSON.stringify(session));
  } catch (error) {
    session = null;
    throw error;
  }
  return session;
}
export function signOut() {
  session = null;
  sessionStorage.removeItem(key);
}
export const create = (type, body) =>
  request("POST", `/api/v1/acquisition/${collections[type]}`, body);
export const update = (type, id, body) =>
  request(
    "PATCH",
    `/api/v1/acquisition/${collections[type]}/${encodeURIComponent(id)}`,
    body,
  );
export const transition = (type, id, action, body = {}) =>
  request(
    "POST",
    `/api/v1/acquisition/${collections[type]}/${encodeURIComponent(id)}/transitions/${action}`,
    body,
  );
export const history = (type, id) =>
  request(
    "GET",
    `/api/v1/acquisition/${collections[type]}/${encodeURIComponent(id)}/history`,
  );
export async function load() {
  const pairs = await Promise.all(
    Object.entries(collections).map(async ([type, path]) => [
      type,
      (await request("GET", `/api/v1/acquisition/${path}?limit=1000`)).items ||
        [],
    ]),
  );
  return Object.fromEntries(pairs);
}
