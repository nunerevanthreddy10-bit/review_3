// Tests a running copy of the app:  npm test   (set BASE_URL to test another address)
// It creates one throwaway account and deletes the predictions it makes.
import assert from "node:assert/strict";
import { test } from "node:test";

const base = `${process.env.BASE_URL ?? "http://localhost:5000"}/api`;
const email = `test-${Date.now()}@example.com`;
const student = { gre: 320, toefl: 110, university_rating: 3, sop: 3.5, lor: 3.5, cgpa: 8.6, research: 1 };
let token, id;

async function call(method, path, body, auth = token) {
  const res = await fetch(base + path, {
    method,
    headers: { "Content-Type": "application/json", ...(auth && { Authorization: `Bearer ${auth}` }) },
    body: body && JSON.stringify(body),
  });
  const type = res.headers.get("content-type") ?? "";
  return { status: res.status, headers: res.headers, data: type.includes("json") ? await res.json() : Buffer.from(await res.arrayBuffer()) };
}

test("private pages need a login", async () => {
  for (const path of ["/account/me", "/predictions", "/models", "/exams"]) assert.equal((await call("GET", path)).status, 401, path);
});

test("register, with clear errors", async () => {
  const bad = await call("POST", "/account/register", { name: "A", email: "nope", password: "short" });
  assert.equal(bad.status, 400);
  assert.deepEqual(Object.keys(bad.data.fields).sort(), ["email", "name", "password"]);
  const good = await call("POST", "/account/register", { name: "Test Student", email, password: "correct horse" });
  assert.equal(good.status, 201);
  assert.equal(good.data.user.passwordHash, undefined);
  assert.match(good.headers.get("set-cookie"), /HttpOnly/);
  token = good.data.token;
  assert.equal((await call("POST", "/account/register", { name: "Again", email: email.toUpperCase(), password: "correct horse" })).status, 409);
});

test("log in", async () => {
  assert.equal((await call("POST", "/account/login", { email, password: "wrong password" })).status, 401);
  assert.equal((await call("POST", "/account/login", { email: { $ne: null }, password: "x" })).status, 400);
  assert.equal((await call("POST", "/account/login", { email, password: "correct horse" })).status, 200);
});

test("predict and save", async () => {
  const bad = await call("POST", "/predictions", { ...student, gre: 500, sop: undefined });
  assert.equal(bad.status, 400);
  assert.deepEqual(Object.keys(bad.data.fields).sort(), ["gre", "sop"]);
  const { status, data } = await call("POST", "/predictions", { ...student, target: "Test University" });
  assert.equal(status, 201);
  assert.ok(data.chance > 0.6 && data.chance < 0.9);
  const sum = data.base + data.factors.reduce((s, f) => s + f.contribution, 0);
  assert.ok(Math.abs(sum - data.chance) < 1e-9);
  id = data.id;
  assert.equal((await call("GET", "/account/me")).data.user.scores.gre, 320);
});

test("history and PDF report", async () => {
  const list = await call("GET", "/predictions");
  assert.equal(list.data.total, 1);
  assert.equal(list.data.items[0].target, "Test University");
  const pdf = await call("GET", `/predictions/${id}/report.pdf`);
  assert.equal(pdf.headers.get("content-type"), "application/pdf");
  assert.equal(pdf.data.subarray(0, 5).toString(), "%PDF-");
});

test("one student cannot open another's prediction", async () => {
  const other = await call("POST", "/account/register", { name: "Other", email: `other-${email}`, password: "correct horse" });
  for (const [method, path] of [["GET", `/predictions/${id}`], ["GET", `/predictions/${id}/report.pdf`], ["DELETE", `/predictions/${id}`]]) {
    assert.equal((await call(method, path, undefined, other.data.token)).status, 404);
  }
  assert.equal((await call("GET", "/predictions/not-an-id")).status, 404);
});

test("SOP rating", async () => {
  assert.equal((await call("POST", "/sop", { text: "Too short." })).status, 422);
  const { data } = await call("POST", "/sop", { text: "I built a research project on crop disease with my professor. ".repeat(10) });
  assert.ok(data.rating >= 1 && data.rating <= 5);
});

test("exam check", async () => {
  const { data } = await call("POST", "/exams/check", { exam: "EAMCET", rank: 20000, category: "BC-A", gender: "Girls" });
  assert.ok(data.total > 0);
  assert.ok(data.results.every((r) => r.category === "BC-A" && r.gender === "Girls"));
  assert.equal((await call("POST", "/exams/check", { exam: "EAMCET", category: "OC" })).status, 400);
});

test("delete", async () => {
  assert.equal((await call("DELETE", `/predictions/${id}`)).status, 204);
  assert.equal((await call("GET", `/predictions/${id}`)).status, 404);
});
