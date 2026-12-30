import { useState } from "react";
import { api } from "../api.js";
import { plural } from "../format.js";
import { Field } from "../ui.jsx";

const LEVEL = { 0: "Missing", 0.5: "Mentioned once", 1: "Covered" };

export default function SopHelper({ onUse }) {
  const [text, setText] = useState("");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [used, setUsed] = useState(false);

  async function analyse() {
    setBusy(true);
    setError("");
    setUsed(false);
    try {
      setResult(await api("/sop", { method: "POST", body: { text } }));
    } catch (err) {
      setResult(null);
      setError(err.message);
    }
    setBusy(false);
  }

  return (
    <details className="sop">
      <summary>Not sure how to rate your statement? Paste it here</summary>
      <Field label="Your Statement of Purpose" hint="The text is analysed and then discarded. It is not saved.">
        {(p) => <textarea {...p} rows={9} value={text} maxLength={20000} onChange={(e) => setText(e.target.value)} />}
      </Field>
      <button type="button" className="button quiet" onClick={analyse} disabled={busy || !text.trim()}>{busy ? "Reading…" : "Suggest a rating"}</button>
      {error && <div className="alert" role="alert">{error}</div>}
      {result && (
        <div className="sop-result" aria-live="polite">
          <div className="row">
            <p className="figure">{result.rating}<small> out of 5</small></p>
            <button type="button" className="button" onClick={() => { onUse(result.rating); setUsed(true); }}>{used ? "Added to the form" : "Use this rating"}</button>
          </div>
          <p className="muted">{plural(result.words, "word")} in {plural(result.sentences, "sentence")}. This checks structure and content. It cannot judge how original or convincing the writing is.</p>
          <div className="grid two">
            <div>
              <h3>What it covers</h3>
              <dl className="pairs">{result.themes.map((t) => <div key={t.key}><dt>{t.label}</dt><dd>{LEVEL[t.covered]}</dd></div>)}</dl>
            </div>
            <div>
              <h3>What to improve</h3>
              {result.improvements.length ? <ul>{result.improvements.map((i) => <li key={i}>{i}</li>)}</ul> : <p>Nothing stood out.</p>}
            </div>
          </div>
        </div>
      )}
    </details>
  );
}
