import { useState } from "react";
import { api } from "../api.js";
import { useSession } from "../session.jsx";
import { Field } from "../ui.jsx";
import { EMPTY, ScoreFields, toNumbers } from "./Predict.jsx";

export default function Profile() {
  const { user, setUser } = useSession();
  const [name, setName] = useState(user.name);
  const [form, setForm] = useState({ ...EMPTY, ...user.scores });
  const [error, setError] = useState(null);
  const [state, setState] = useState("");

  async function submit(e) {
    e.preventDefault();
    setState("saving");
    setError(null);
    try {
      const data = await api("/account/me", { method: "PUT", body: { name, scores: toNumbers(form) } });
      setUser(data.user);
      setState("saved");
    } catch (err) {
      setError(err);
      setState("");
    }
  }
  // Score errors arrive as "scores.gre"
  const fields = Object.fromEntries(Object.entries(error?.fields ?? {}).map(([k, v]) => [k.replace("scores.", ""), v]));
  return (
    <>
      <h1>Your profile</h1>
      <p className="lead">Saved scores fill in the estimate form for you.</p>
      <form onSubmit={submit} onChange={() => setState("")} noValidate>
        <Field label="Name" error={fields.name}>{(p) => <input {...p} value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" />}</Field>
        <ScoreFields form={form} set={(k, v) => setForm((f) => ({ ...f, [k]: v }))} fields={fields} />
        {error && <div className="alert" role="alert">{Object.keys(fields).length ? "Check the fields marked above." : error.message}</div>}
        <div className="row actions"><button className="button" disabled={state === "saving"}>Save profile</button>{state === "saved" && <span role="status">Saved</span>}</div>
      </form>
      <p className="muted">Email: {user.email}</p>
    </>
  );
}
