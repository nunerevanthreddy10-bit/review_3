import { useCallback, useEffect, useId, useState } from "react";
import { api } from "./api.js";
import { factorValue, percent, points } from "./format.js";

/** Loads one API path and keeps track of waiting and errors. */
export function useLoad(path) {
  const [state, setState] = useState({ data: null, error: "" });
  const [round, setRound] = useState(0);
  useEffect(() => {
    let current = true;
    setState((s) => ({ data: s.data, error: "" }));
    api(path)
      .then((data) => current && setState({ data, error: "" }))
      .catch((err) => current && setState({ data: null, error: err.message }));
    return () => {
      current = false;
    };
  }, [path, round]);
  return { ...state, reload: useCallback(() => setRound((n) => n + 1), []) };
}

export function Waiting({ error, retry, children = "Loading…" }) {
  if (!error) return <p className="muted" role="status">{children}</p>;
  return (
    <div className="alert" role="alert">
      <p>{error}</p>
      {retry && <button type="button" className="button quiet" onClick={retry}>Try again</button>}
    </div>
  );
}

export function Field({ label, hint, error, children }) {
  const id = useId();
  const described = [hint && `${id}-hint`, error && `${id}-error`].filter(Boolean).join(" ") || undefined;
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      {children({ id, "aria-describedby": described, "aria-invalid": error ? true : undefined })}
      {hint && <p className="hint" id={`${id}-hint`}>{hint}</p>}
      {error && <p className="field-error" id={`${id}-error`}>{error}</p>}
    </div>
  );
}

/** SHAP chart: bars start at the average student and point right (raised) or left (lowered). */
export function FactorChart({ factors }) {
  const max = Math.max(...factors.map((f) => Math.abs(f.contribution)), 0.001);
  return (
    <figure className="factors">
      <div className="legend" aria-hidden="true">
        <span><i className="key down" /> Lowered it</span>
        <span><i className="key up" /> Raised it</span>
      </div>
      <ul>
        {factors.map((f) => {
          const up = f.contribution >= 0;
          const width = `${(Math.abs(f.contribution) / max) * 100}%`;
          return (
            <li key={f.feature} title={`${f.label}: ${points(f.contribution)} percentage points`}>
              <span className="factor-name">{f.label} <b>{factorValue(f)}</b></span>
              <span className="track left">{!up && <><em>{points(f.contribution)}</em><i className="bar down" style={{ "--w": width }} /></>}</span>
              <span className="track right">{up && <><i className="bar up" style={{ "--w": width }} /><em>{points(f.contribution)}</em></>}</span>
            </li>
          );
        })}
      </ul>
    </figure>
  );
}

export function Bars({ items, format }) {
  const max = Math.max(...items.map((i) => i.value));
  return (
    <ul className="bars">
      {items.map((i) => (
        <li key={i.label}>
          <span>{i.label}</span>
          <span className="track"><i className="bar up" style={{ "--w": `${(i.value / max) * 100}%` }} /><em>{format(i.value)}</em></span>
        </li>
      ))}
    </ul>
  );
}

/** Where the estimate sits between 0 and 100%, with its usual range. */
export function Gauge({ chance, low, high }) {
  return (
    <div className="gauge" role="img" aria-label={`Estimate ${percent(chance)}, usual range ${percent(low)} to ${percent(high)}`}>
      <div className="gauge-track">
        <i className="gauge-range" style={{ left: `${low * 100}%`, width: `${(high - low) * 100}%` }} />
        <i className="gauge-dot" style={{ left: `${chance * 100}%` }} />
      </div>
      <div className="gauge-ends"><span>0%</span><span>50%</span><span>100%</span></div>
    </div>
  );
}
