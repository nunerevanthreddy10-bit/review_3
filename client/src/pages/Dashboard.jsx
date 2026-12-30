import { Link } from "react-router";
import { day, percent } from "../format.js";
import { useSession } from "../session.jsx";
import { Bars, FactorChart, Gauge, useLoad, Waiting } from "../ui.jsx";

/** Estimates over time, oldest first. */
function Trend({ items }) {
  const w = 640, h = 170, left = 40, right = 48, top = 14, bottom = 26;
  const x = (i) => left + (i / (items.length - 1)) * (w - left - right);
  const y = (v) => top + (1 - v) * (h - top - bottom);
  const last = items.length - 1;
  return (
    <figure className="trend">
      <svg viewBox={`0 0 ${w} ${h}`} role="img" aria-label={`Your estimates went from ${percent(items[0].chance)} to ${percent(items[last].chance)}`}>
        {[0, 0.5, 1].map((v) => (
          <g key={v}><line x1={left} x2={w - right} y1={y(v)} y2={y(v)} className="gridline" /><text x={left - 8} y={y(v) + 4} textAnchor="end">{percent(v)}</text></g>
        ))}
        <polyline points={items.map((p, i) => `${x(i)},${y(p.chance)}`).join(" ")} className="line" />
        {items.map((p, i) => (
          <circle key={p.id} cx={x(i)} cy={y(p.chance)} r="5" className="dot"><title>{`${p.target || "Estimate"}, ${day(p.createdAt)}: ${percent(p.chance)}`}</title></circle>
        ))}
        <text x={x(last) + 11} y={y(items[last].chance) + 4} className="strong">{percent(items[last].chance)}</text>
        <text x={left} y={h - 4}>{day(items[0].createdAt)}</text>
        <text x={w - right} y={h - 4} textAnchor="end">{day(items[last].createdAt)}</text>
      </svg>
    </figure>
  );
}

export default function Dashboard() {
  const { user } = useSession();
  const { data, error, reload } = useLoad("/predictions");
  const models = useLoad("/models");
  if (!data) return <Waiting error={error} retry={reload} />;
  const [latest] = data.items;
  if (!latest) {
    return (
      <>
        <h1>Welcome, {user.name}</h1>
        <p className="lead">Enter your scores to get your first estimate. It takes about two minutes.</p>
        <div className="row actions">
          <Link className="button" to="/predict">Get my estimate</Link>
          <Link className="button quiet" to="/exams">Check an Indian entrance exam</Link>
        </div>
      </>
    );
  }
  return (
    <>
      <div className="row"><h1>Dashboard</h1><Link className="button" to="/predict">New estimate</Link></div>
      <section className="result">
        <p className="huge">{percent(latest.chance)}</p>
        <div>
          <p><b>{latest.target || "Latest estimate"}</b>, {day(latest.createdAt)}. <Link to={`/results/${latest.id}`}>See the full result</Link></p>
          <Gauge {...latest} />
        </div>
      </section>
      <div className="grid two wide">
        <section>
          <h2>What moved it most</h2>
          <FactorChart factors={latest.factors.slice(0, 4)} />
        </section>
        <section>
          <h2>What matters most overall</h2>
          {models.data
            ? <><p className="muted">Average effect across students, in percentage points</p><Bars items={models.data.importance.map((i) => ({ label: i.label, value: i.mean_abs_shap }))} format={(v) => (v * 100).toFixed(1)} /></>
            : <Waiting error={models.error} retry={models.reload} />}
        </section>
      </div>
      {data.items.length > 1 && (
        <section>
          <h2>Your estimates so far</h2>
          <Trend items={data.items.slice().reverse()} />
          <Link to="/history">See all {data.total}</Link>
        </section>
      )}
    </>
  );
}
