import { useState } from "react";
import { api } from "../api.js";
import { count, plural } from "../format.js";
import { Field, useLoad, Waiting } from "../ui.jsx";
import { Pager } from "./History.jsx";

const BANDS = {
  comfortable: ["Comfortable", "Your rank is at least 20% better than the closing rank"],
  within: ["Within", "Your rank is inside the closing rank"],
  close: ["Just missed", "Your rank is up to 10% past the closing rank"],
  beyond: ["Beyond", "Your rank is more than 10% past the closing rank"],
};
const REGIONS = { AU: "Andhra University area (AU)", SVU: "Sri Venkateswara University area (SVU)", APUR: "APUR (as printed in the list)" };
const NAMES = { EAMCET: "EAMCET", NEET: "NEET", PGCET: "PGCET" };

function Check({ info }) {
  const [form, setForm] = useState({ rank: "", category: "", gender: "", region: "", course: "", college: "" });
  const [result, setResult] = useState(null);
  const [asked, setAsked] = useState(null);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const bind = (key) => ({ value: form[key], onChange: (e) => setForm({ ...form, [key]: e.target.value }) });

  async function run(query) {
    setBusy(true);
    setError(null);
    try {
      setResult(await api("/exams/check", { method: "POST", body: query }));
      setAsked(query);
    } catch (err) {
      setError(err);
    }
    setBusy(false);
  }
  function submit(e) {
    e.preventDefault();
    run({ ...form, exam: info.exam, rank: form.rank === "" ? undefined : Number(form.rank), page: 1 });
  }

  if (!info.available) {
    return <div className="alert note"><p>{info.missing}</p><a href={info.site} target="_blank" rel="noreferrer">{info.authority}</a></div>;
  }
  const choose = (key, options, any, names = {}) => (p) => (
    <select {...p} {...bind(key)}>
      <option value="">{any}</option>
      {options.map((o) => <option key={o} value={o}>{names[o] ?? o}</option>)}
    </select>
  );
  const fields = error?.fields ?? {};
  return (
    <>
      <form onSubmit={submit} noValidate>
        <div className="grid three">
          <Field label={info.rank_label} error={fields.rank}>{(p) => <input {...p} {...bind("rank")} type="number" min="1" inputMode="numeric" />}</Field>
          <Field label="Reservation category" error={fields.category}>{choose("category", info.categories, "Choose")}</Field>
          {info.genders.length > 1 && <Field label="Gender">{choose("gender", info.genders, "Both")}</Field>}
          {info.regions.length > 1 && <Field label="Local area">{choose("region", info.regions, "All", REGIONS)}</Field>}
          {info.courses.length > 1 && <Field label="Course">{choose("course", info.courses, "All courses")}</Field>}
          <Field label="College or place">{(p) => <input {...p} {...bind("college")} maxLength={100} placeholder="All" />}</Field>
        </div>
        {error && !Object.keys(fields).length && <div className="alert" role="alert">{error.message}</div>}
        <button className="button" disabled={busy}>{busy ? "Checking…" : "Check my rank"}</button>
      </form>
      {result && (
        <section aria-live="polite">
          <h2>{result.total ? `${plural(result.total, "seat type")} to consider` : "Nothing within reach of this rank"}</h2>
          <p className="muted">{["comfortable", "within", "close", "beyond"].map((b) => `${count(result.counts[b])} ${BANDS[b][0].toLowerCase()}`).join(", ")}.</p>
          {result.total > 0 && (
            <div className="table-wrap">
              <table>
                <thead><tr><th>College</th><th>Course</th>{info.regions.length > 1 && <th>Area</th>}{info.genders.length > 1 && <th>Gender</th>}<th className="num">Closing rank</th><th>Your rank</th></tr></thead>
                <tbody>
                  {result.results.map((r) => (
                    <tr key={[r.college_code, r.course, r.region, r.gender].join()}>
                      <td>{r.college} <small className="muted">{r.college_code}{info.exam !== "PGCET" && r.place ? `, ${r.place}` : ""}</small></td>
                      <td>{r.course}</td>
                      {info.regions.length > 1 && <td>{r.region}</td>}
                      {info.genders.length > 1 && <td>{r.gender}</td>}
                      <td className="num">{count(r.closing_rank)}</td>
                      <td><span className={`band ${r.band}`} title={BANDS[r.band][1]}>{BANDS[r.band][0]}</span></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {result.pages > 1 && <Pager page={result.page} pages={result.pages} go={(page) => run({ ...asked, page })} />}
          <p className="muted">“Comfortable” means your rank is at least 20% better than the closing rank. “Just missed” means it is up to 10% past it.</p>
        </section>
      )}
      <p className="muted">Source: {info.source}, <a href={info.site} target="_blank" rel="noreferrer">{info.authority}</a>. {info.note} Closing ranks change every year, so this is a guide and not a promise of a seat.</p>
    </>
  );
}

export default function Exams() {
  const { data, error, reload } = useLoad("/exams");
  const [exam, setExam] = useState("EAMCET");
  if (!data) return <Waiting error={error} retry={reload} />;
  const info = data.find((e) => e.exam === exam);
  return (
    <>
      <h1>Exam check</h1>
      <p className="lead">Compare your rank with official closing ranks from an earlier year.</p>
      <div className="segments" role="group" aria-label="Exam">
        {data.map((e) => <button type="button" key={e.exam} aria-pressed={e.exam === exam} onClick={() => setExam(e.exam)}>{NAMES[e.exam]}</button>)}
      </div>
      <h2>{info.label}</h2>
      <Check info={info} key={exam} />
    </>
  );
}
