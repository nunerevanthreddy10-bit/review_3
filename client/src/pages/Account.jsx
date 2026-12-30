import { useState } from "react";
import { Link } from "react-router";
import { api } from "../api.js";
import { useSession } from "../session.jsx";
import { Field } from "../ui.jsx";

export default function Account({ mode }) {
  const { setUser } = useSession();
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const joining = mode === "register";
  const bind = (key) => ({ value: form[key], onChange: (e) => setForm({ ...form, [key]: e.target.value }), required: true });

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const { email, password, name } = form;
      const data = await api(`/account/${mode}`, { method: "POST", body: joining ? { name, email, password } : { email, password } });
      setUser(data.user);
    } catch (err) {
      setError(err);
      setBusy(false);
    }
  }

  const fields = error?.fields ?? {};
  return (
    <form onSubmit={submit} className="account" noValidate>
      <h2>{joining ? "Create your account" : "Log in"}</h2>
      {error && !Object.keys(fields).length && <div className="alert" role="alert">{error.message}</div>}
      {joining && <Field label="Name" error={fields.name}>{(p) => <input {...p} {...bind("name")} autoComplete="name" />}</Field>}
      <Field label="Email" error={fields.email}>{(p) => <input {...p} {...bind("email")} type="email" autoComplete="email" />}</Field>
      <Field label="Password" hint={joining ? "At least 8 characters" : undefined} error={fields.password}>
        {(p) => <input {...p} {...bind("password")} type="password" autoComplete={joining ? "new-password" : "current-password"} />}
      </Field>
      <button className="button" disabled={busy}>{busy ? "Please wait…" : joining ? "Create account" : "Log in"}</button>
      <p>{joining ? <>Already registered? <Link to="/login">Log in</Link></> : <>New here? <Link to="/register">Create an account</Link></>}</p>
    </form>
  );
}
