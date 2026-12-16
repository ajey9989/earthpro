import { useQuery } from "@tanstack/react-query";
import { lazy, Suspense, useEffect, useState } from "react";
import { Link, Navigate, NavLink, Route, Routes, useNavigate } from "react-router-dom";
import { api, hasSession, logout, refresh, token } from "./lib/api";
import Login from "./pages/Login";

const Landing = lazy(() => import("./landing/Landing"));
const Overview = lazy(() => import("./pages/Overview"));
const MapPage = lazy(() => import("./pages/MapPage"));
const Investigations = lazy(() => import("./pages/Investigations"));
const InvestigationDetail = lazy(() => import("./pages/InvestigationDetail"));
const Catalogue = lazy(() => import("./pages/Catalogue"));
const Domain = lazy(() => import("./pages/Domain"));
const Monitoring = lazy(() => import("./pages/Monitoring"));
const Reports = lazy(() => import("./pages/Reports"));
const Users = lazy(() => import("./pages/Users"));
const Settings = lazy(() => import("./pages/Settings"));

const NAV = [
  ["", "Overview"], ["map", "Earth map"], ["investigations", "Investigations"], ["catalogue", "Data catalogue"],
  ["intel/vegetation", "Forest"], ["intel/water", "Water"], ["intel/flood", "Flood"],
  ["intel/wildlife", "Wildlife"], ["intel/habitat", "Habitat"], ["intel/climate", "Climate"],
  ["monitoring", "Alerts & monitoring"], ["reports", "Reports"], ["users", "Users"], ["settings", "Settings"],
];

function Shell() {
  const [ready, setReady] = useState(Boolean(token()));
  const navigate = useNavigate();
  useEffect(() => {
    if (!ready) void refresh().then((ok) => (ok ? setReady(true) : navigate("/login")));
  }, [ready, navigate]);
  const me = useQuery({ queryKey: ["me"], queryFn: () => api("/users/me"), enabled: ready });
  if (!hasSession()) return <Navigate to="/login" replace />;
  if (!ready) return <p className="muted p-8">Restoring session…</p>;
  return (
    <div className="shell">
      <nav className="side" aria-label="Main">
        <Link to="/" className="brand mb-4 px-2 !text-sm"><span className="brand-mark">▲</span>EarthSentinel</Link>
        {NAV.filter(([path]) => path !== "users" || me.data?.role === "admin").map(([path, name]) => (
          <NavLink key={path} to={`/app/${path}`} end={path === ""}>{name}</NavLink>
        ))}
        <button className="btn btn-ghost btn-sm mt-auto" onClick={() => { logout(); navigate("/"); }}>Sign out</button>
      </nav>
      <main className="main">
        <Suspense fallback={<p className="muted">Loading…</p>}>
          <Routes>
            <Route index element={<Overview />} />
            <Route path="map" element={<MapPage />} />
            <Route path="investigations" element={<Investigations />} />
            <Route path="investigations/:id" element={<InvestigationDetail />} />
            <Route path="catalogue" element={<Catalogue />} />
            <Route path="intel/:domain" element={<Domain />} />
            <Route path="monitoring" element={<Monitoring />} />
            <Route path="reports" element={<Reports />} />
            <Route path="users" element={<Users />} />
            <Route path="settings" element={<Settings />} />
            <Route path="*" element={<Navigate to="/app" replace />} />
          </Routes>
        </Suspense>
      </main>
    </div>
  );
}

export default function App() {
  return (
    <Suspense fallback={null}>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/login" element={<Login />} />
        <Route path="/app/*" element={<Shell />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Suspense>
  );
}
