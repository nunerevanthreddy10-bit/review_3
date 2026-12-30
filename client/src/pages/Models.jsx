import { Bars, useLoad, Waiting } from "../ui.jsx";

const three = (v) => v.toFixed(3);

export default function Models() {
  const { data, error, reload } = useLoad("/models");
  if (!data) return <Waiting error={error} retry={reload} />;
  const { models, selected, data: rows, importance } = data;
  return (
    <>
      <h1>How the models compare</h1>
      <p className="lead">Seven models learned from the same {rows.train} students and were tested on {rows.test} others they had never seen.</p>
      <div className="table-wrap">
        <table>
          <thead><tr><th>Model</th><th className="num">MAE</th><th className="num">RMSE</th><th className="num">R²</th><th className="num">RMSE in cross-validation</th></tr></thead>
          <tbody>
            {models.map((m) => (
              <tr key={m.name} className={m.name === selected.name ? "chosen" : ""}>
                <td>{m.name} {m.name === selected.name && <span className="band within">Used by this app</span>}</td>
                <td className="num">{three(m.test.mae)}</td><td className="num">{three(m.test.rmse)}</td><td className="num">{three(m.test.r2)}</td><td className="num">{m.cv.rmse.toFixed(4)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p>MAE and RMSE measure the size of the errors, so lower is better. R² measures how much of the difference between students the model explains, so higher is better. The app uses the model with the lowest error in cross-validation. The top models are very close to each other.</p>
      <section>
        <h2>What matters most</h2>
        <p className="muted">Average effect on the estimate across the {rows.test} test students, in percentage points (mean absolute SHAP value)</p>
        <Bars items={importance.map((i) => ({ label: i.label, value: i.mean_abs_shap }))} format={(v) => (v * 100).toFixed(1)} />
      </section>
    </>
  );
}
