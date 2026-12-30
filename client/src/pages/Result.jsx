import { Link, useParams } from "react-router";
import { day, percent } from "../format.js";
import { FactorChart, Gauge, useLoad, Waiting } from "../ui.jsx";

export default function Result() {
  const { id } = useParams();
  const { data: p, error, reload } = useLoad(`/predictions/${id}`);
  if (!p) return <Waiting error={error} retry={reload} />;
  return (
    <>
      <h1>{p.target || "Your estimate"}</h1>
      <p className="muted">{day(p.createdAt)}</p>
      <section className="result">
        <p className="huge">{percent(p.chance)}</p>
        <div>
          <p>Estimated chance of admission. In testing, about 8 in 10 estimates were close enough that the true figure would be between {percent(p.low)} and {percent(p.high)}.</p>
          <Gauge {...p} />
        </div>
      </section>
      {p.warnings.map((w) => <div className="alert note" key={w}>{w}</div>)}
      <section>
        <h2>What moved your estimate</h2>
        <p>The average student in the training data gets {percent(p.base)}. Each bar shows how many percentage points a part of your profile added or took away.</p>
        <FactorChart factors={p.factors} />
      </section>
      <div className="row actions">
        <a className="button" href={`/api/predictions/${p.id}/report.pdf`}>Download PDF report</a>
        <Link className="button quiet" to="/predict">Change something and try again</Link>
      </div>
      <p className="muted">Calculated with {p.modelName}. Universities also consider things this model does not see.</p>
    </>
  );
}
