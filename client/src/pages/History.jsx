import { useState } from "react";
import { Link } from "react-router";
import { api } from "../api.js";
import { day, percent } from "../format.js";
import { useLoad, Waiting } from "../ui.jsx";

export default function History() {
  const [page, setPage] = useState(1);
  const { data, error, reload } = useLoad(`/predictions?page=${page}`);
  const [confirming, setConfirming] = useState(null);
  const [problem, setProblem] = useState("");

  async function remove(id) {
    setProblem("");
    try {
      await api(`/predictions/${id}`, { method: "DELETE" });
      setConfirming(null);
      if (data.items.length === 1 && page > 1) setPage(page - 1);
      else reload();
    } catch (err) {
      setProblem(err.message);
    }
  }

  if (!data) return <Waiting error={error} retry={reload} />;
  return (
    <>
      <h1>History</h1>
      {problem && <div className="alert" role="alert">{problem}</div>}
      {!data.total ? (
        <p>Your estimates will be listed here. <Link to="/predict">Get your first one</Link></p>
      ) : (
        <div className="table-wrap">
          <table>
            <thead><tr><th>Date</th><th>University or course</th><th className="num">GRE</th><th className="num">TOEFL</th><th className="num">CGPA</th><th className="num">Estimate</th><th><span className="sr">Actions</span></th></tr></thead>
            <tbody>
              {data.items.map((p) => (
                <tr key={p.id}>
                  <td>{day(p.createdAt)}</td>
                  <td><Link to={`/results/${p.id}`}>{p.target || "Estimate"}</Link></td>
                  <td className="num">{p.input.gre}</td><td className="num">{p.input.toefl}</td><td className="num">{p.input.cgpa}</td>
                  <td className="num"><b>{percent(p.chance)}</b></td>
                  <td className="tools">
                    {confirming === p.id
                      ? <><button type="button" className="link danger" onClick={() => remove(p.id)}>Delete for good</button> <button type="button" className="link" onClick={() => setConfirming(null)}>Keep</button></>
                      : <><a href={`/api/predictions/${p.id}/report.pdf`}>PDF</a> <button type="button" className="link" onClick={() => setConfirming(p.id)}>Delete</button></>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {data.pages > 1 && <Pager page={page} pages={data.pages} go={setPage} />}
    </>
  );
}

export function Pager({ page, pages, go }) {
  return (
    <div className="row pager">
      <button type="button" className="button quiet" disabled={page <= 1} onClick={() => go(page - 1)}>Previous</button>
      <span>Page {page} of {pages}</span>
      <button type="button" className="button quiet" disabled={page >= pages} onClick={() => go(page + 1)}>Next</button>
    </div>
  );
}
