import { useState } from "react";
import { useNavigate } from "react-router";
import { api } from "../api.js";
import { useSession } from "../session.jsx";
import { Field } from "../ui.jsx";
import SopHelper from "./SopHelper.jsx";

export const RATINGS = [1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5];
export const EMPTY = { gre: "", toefl: "", university_rating: "", sop: "", lor: "", cgpa: "", research: "" };

/** Blank inputs are left out, so the server can say which ones are missing. */
export const toNumbers = (form) =>
  Object.fromEntries(Object.keys(EMPTY).filter((k) => form[k] !== "" && form[k] != null).map((k) => [k, Number(form[k])]));

export function ScoreFields({ form, set, fields, sopExtra }) {
  const bind = (key) => ({ value: form[key], onChange: (e) => set(key, e.target.value) });
  const ratings = (key, options) => (p) => (
    <select {...p} {...bind(key)}>
      <option value="">Choose</option>
      {options.map((r) => <option key={r} value={r}>{r}</option>)}
    </select>
  );
  return (
    <>
      <fieldset>
        <legend>Scores</legend>
        <div className="grid three">
          <Field label="GRE score" hint="260 to 340" error={fields.gre}>{(p) => <input {...p} {...bind("gre")} type="number" min="260" max="340" inputMode="numeric" />}</Field>
          <Field label="TOEFL score" hint="0 to 120" error={fields.toefl}>{(p) => <input {...p} {...bind("toefl")} type="number" min="0" max="120" inputMode="numeric" />}</Field>
          <Field label="CGPA" hint="Out of 10" error={fields.cgpa}>{(p) => <input {...p} {...bind("cgpa")} type="number" min="0" max="10" step="0.01" inputMode="decimal" />}</Field>
        </div>
      </fieldset>
      <fieldset>
        <legend>Application</legend>
        <div className="grid three">
          <Field label="University rating" hint="5 is the most competitive" error={fields.university_rating}>{ratings("university_rating", [1, 2, 3, 4, 5])}</Field>
          <Field label="Recommendation letters" hint="5 is the strongest" error={fields.lor}>{ratings("lor", RATINGS)}</Field>
          <Field label="Research experience" error={fields.research}>
            {(p) => <select {...p} {...bind("research")}><option value="">Choose</option><option value="1">Yes</option><option value="0">No</option></select>}
          </Field>
          <Field label="Statement of Purpose" hint="5 is the strongest" error={fields.sop}>{ratings("sop", RATINGS)}</Field>
        </div>
        {sopExtra}
      </fieldset>
    </>
  );
}

export default function Predict() {
  const { user, setUser } = useSession();
  const navigate = useNavigate();
  const [form, setForm] = useState({ ...EMPTY, ...user.scores, target: "" });
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const set = (key, value) => setForm((f) => ({ ...f, [key]: value }));

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    const scores = toNumbers(form);
    try {
      const saved = await api("/predictions", { method: "POST", body: { ...scores, target: form.target } });
      setUser({ ...user, scores });
      navigate(`/results/${saved.id}`);
    } catch (err) {
      setError(err);
      setBusy(false);
      requestAnimationFrame(() => document.querySelector("[aria-invalid]")?.focus());
    }
  }

  return (
    <>
      <h1>New estimate</h1>
      <p className="lead">For master’s programmes that ask for the GRE and TOEFL. For Indian entrance exams, use the exam check.</p>
      <form onSubmit={submit} noValidate>
        <ScoreFields form={form} set={set} fields={error?.fields ?? {}} sopExtra={<SopHelper onUse={(r) => set("sop", r)} />} />
        <Field label="University or course (optional)" hint="Only used to label this estimate in your history" error={error?.fields.target}>
          {(p) => <input {...p} value={form.target} onChange={(e) => set("target", e.target.value)} maxLength={120} />}
        </Field>
        {error && <div className="alert" role="alert">{Object.keys(error.fields).length ? "Check the fields marked above." : error.message}</div>}
        <button className="button" disabled={busy}>{busy ? "Working it out…" : "Get my estimate"}</button>
      </form>
    </>
  );
}
