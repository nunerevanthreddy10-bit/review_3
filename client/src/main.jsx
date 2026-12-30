import "@fontsource-variable/instrument-sans";
import "./style.css";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Navigate, NavLink, Outlet, Route, Routes, useLocation } from "react-router";
import { SessionProvider, useSession } from "./session.jsx";
import { Waiting } from "./ui.jsx";
import Account from "./pages/Account.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import Exams from "./pages/Exams.jsx";
import History from "./pages/History.jsx";
import Models from "./pages/Models.jsx";
import Predict from "./pages/Predict.jsx";
import Profile from "./pages/Profile.jsx";
import Result from "./pages/Result.jsx";

function Brand() {
  return <span className="brand"><img src="/icon.svg" alt="" width="28" height="28" /> AdmitAI</span>;
}

function Shell() {
  const { user, logout, error, check } = useSession();
  const location = useLocation();
  if (user === undefined) return <main className="center"><Waiting error={error} retry={check} /></main>;
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  return (
    <>
      <header className="top">
        <NavLink to="/" aria-label="AdmitAI home"><Brand /></NavLink>
        <nav aria-label="Main">
          <NavLink to="/" end>Dashboard</NavLink>
          <NavLink to="/predict">New estimate</NavLink>
          <NavLink to="/exams">Exam check</NavLink>
          <NavLink to="/history">History</NavLink>
          <NavLink to="/models">Models</NavLink>
        </nav>
        <div className="who">
          <NavLink to="/profile">{user.name}</NavLink>
          <button type="button" className="link" onClick={logout}>Log out</button>
        </div>
      </header>
      <main><Outlet /></main>
      <footer>Estimates are for guidance only. They are not admission decisions.</footer>
    </>
  );
}

function SignedOut({ mode }) {
  const { user } = useSession();
  const from = useLocation().state?.from ?? "/";
  if (user) return <Navigate to={from} replace />;
  return (
    <div className="split">
      <section className="pitch">
        <Brand />
        <h1>Know where you stand before you apply.</h1>
        <p>Enter your scores to get an estimated chance of admission to a master’s programme, and see which parts of your profile raised or lowered it.</p>
      </section>
      <main className="center"><Account mode={mode} key={mode} /></main>
    </div>
  );
}

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <BrowserRouter>
      <SessionProvider>
        <Routes>
          <Route path="/login" element={<SignedOut mode="login" />} />
          <Route path="/register" element={<SignedOut mode="register" />} />
          <Route element={<Shell />}>
            <Route index element={<Dashboard />} />
            <Route path="predict" element={<Predict />} />
            <Route path="results/:id" element={<Result />} />
            <Route path="exams" element={<Exams />} />
            <Route path="history" element={<History />} />
            <Route path="models" element={<Models />} />
            <Route path="profile" element={<Profile />} />
            <Route path="*" element={<><h1>Page not found</h1><p>Use the menu to find what you need.</p></>} />
          </Route>
        </Routes>
      </SessionProvider>
    </BrowserRouter>
  </StrictMode>,
);
