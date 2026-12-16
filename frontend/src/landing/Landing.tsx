import Lenis from "lenis";
import { useEffect, useRef, type CSSProperties } from "react";
import { Link } from "react-router-dom";
import { icons } from "../components/icons";
import { mountPlanet } from "./planetScene";

const delay = (ms: number) => ({ "--rd": `${ms}ms` }) as CSSProperties;

const FEATURES = [
  ["workflow", "Investigation workflows", "An orchestrator plans which analyses to run, executes them in order, and records every tool call."],
  ["analytics", "Change detection", "Cloud-masked HLS composites compared with the same season in previous years, not with a single image."],
  ["agents", "Specialist agents", "Vegetation, water, climate, flood, habitat, wildlife and infrastructure, each limited to approved tools."],
  ["bolt", "Monitoring and alerts", "Register a region, set a threshold, and get an alert when newer imagery crosses it."],
  ["shield", "Traceable evidence", "Every finding names its source, dates, pipeline version, quality and limitations."],
  ["globe", "Honest uncertainty", "Contradicting evidence is kept and missing data is listed. Support scores are not probabilities."],
] as const;

const ILLUSTRATION = [
  ["Data coverage", 90], ["Source quality", 72], ["Corroboration", 48], ["Contradiction", 34],
] as const;

const STATS = [
  ["30 m", "HLS analysis pixel"], ["7", "Environmental domains"],
  ["8", "Data source adapters"], ["4", "Testable hypotheses"],
];

export default function Landing() {
  const canvas = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const dispose = mountPlanet(canvas.current!);
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const targets = document.querySelectorAll("[data-reveal]");
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((e) => {
        if (e.isIntersecting) {
          e.target.classList.add("in");
          observer.unobserve(e.target);
        }
      });
    }, { threshold: 0.18, rootMargin: "0px 0px -8% 0px" });
    targets.forEach((el) => (reduced ? el.classList.add("in") : observer.observe(el)));

    let raf = 0;
    const lenis = reduced ? null : new Lenis({ duration: 1.15, smoothWheel: true, touchMultiplier: 1.5 });
    if (lenis) {
      const tick = (t: number) => {
        lenis.raf(t);
        raf = requestAnimationFrame(tick);
      };
      raf = requestAnimationFrame(tick);
    }
    return () => {
      dispose();
      observer.disconnect();
      cancelAnimationFrame(raf);
      lenis?.destroy();
    };
  }, []);

  return (
    <div className="landing">
      <canvas ref={canvas} className="planet-canvas" aria-hidden="true" />
      <div className="page" id="top">
        <header className="hero">
          <nav className="nav">
            <a className="brand" href="#top"><span className="brand-mark">▲</span>EarthSentinel</a>
            <div className="nav-links">
              <a href="#features">Capabilities</a><a href="#solutions">Evidence</a>
              <a href="#cta">Get started</a><a href="/api/v1/docs">API</a>
            </div>
            <Link className="btn btn-ghost" to="/login">Sign In</Link>
          </nav>
          <div className="hero-inner">
            <h1 className="hero-title" data-reveal style={delay(60)}>
              Detect the Change.<br />Weigh the <em>Evidence</em>
            </h1>
            <p className="hero-sub" data-reveal style={delay(180)}>
              Satellite imagery, climate, terrain and biodiversity data brought into one
              investigation — with sources, contradictions and gaps shown.
            </p>
            <div className="hero-actions" data-reveal style={delay(300)}>
              <Link className="btn btn-primary" to="/app">Open Control Centre {icons.arrow}</Link>
              <a className="btn btn-outline" href="#features">See How It Works</a>
            </div>
          </div>
        </header>
        <div className="logos" data-reveal style={delay(420)}>
          <div className="logos-label">Built on open data from</div>
          <div className="logos-row">
            {["NASA HLS", "NASA POWER", "Copernicus DEM", "GBIF", "OpenStreetMap", "Planetary Computer"]
              .map((name) => <span className="logo" key={name}>{name}</span>)}
          </div>
        </div>

        <section className="section features" id="features">
          <div className="section-head">
            <span className="eyebrow" data-reveal>Everything in orbit</span>
            <h2 data-reveal style={delay(80)}>One platform to investigate environmental change</h2>
            <p data-reveal style={delay(160)}>
              Independent observations are brought together, compared with their own history, and
              turned into an evidence-backed report a person can review.
            </p>
          </div>
          <div className="feature-grid">
            {FEATURES.map(([key, title, text], i) => (
              <article className="card" key={title} data-reveal style={delay(i * 90)}>
                <div className="card-icon">{icons[key]}</div>
                <h3>{title}</h3>
                <p>{text}</p>
              </article>
            ))}
          </div>
        </section>

        <section className="section showcase" id="solutions">
          <div className="showcase-grid">
            <div className="showcase-copy">
              <span className="eyebrow" data-reveal>Built for scrutiny</span>
              <h2 data-reveal style={delay(90)}>A possible cause is never shown as a proven one</h2>
              <p data-reveal style={delay(180)}>
                Observations, interpretations and unknowns stay separate. Each hypothesis lists
                what supports it, what contradicts it and what is missing, then waits for a
                human reviewer.
              </p>
              <div data-reveal style={{ ...delay(270), marginTop: 28 }}>
                <Link className="btn btn-primary" to="/app/investigations">
                  Explore investigations {icons.arrow}
                </Link>
              </div>
            </div>
            <div className="dashboard" data-reveal style={delay(160)}>
              <div className="dash-top">
                <span>Evidence view</span>
                <span className="dash-live"><i />Illustration, not real data</span>
              </div>
              <div className="dash-bars" aria-hidden="true">
                {[62, 88, 47, 95, 71, 80, 58].map((height, i) => (
                  <div className="dash-bar" key={i} style={{ height: `${height}%`, animationDelay: `${i * 90}ms` }} />
                ))}
              </div>
              <div className="dash-rows">
                {ILLUSTRATION.map(([label, value]) => (
                  <div className="dash-row" key={label}>
                    <span>{label}</span>
                    <span className="dash-track">
                      <span className="dash-fill" style={{ "--w": `${value}%` } as CSSProperties} />
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>
          <div className="stats">
            {STATS.map(([value, label], i) => (
              <div className="stat" key={label} data-reveal style={delay(i * 80)}>
                <div className="stat-value">{value}</div>
                <div className="stat-label">{label}</div>
              </div>
            ))}
          </div>
        </section>

        <section className="section cta" id="cta">
          <div className="cta-card">
            <span className="eyebrow" data-reveal style={delay(60)}>Ready when you are</span>
            <h2 data-reveal style={delay(140)}>Start with a region you care about</h2>
            <p data-reveal style={delay(220)}>
              Draw a boundary, pick a period, and review what the data can and cannot tell you.
              Results are research estimates, not official warnings.
            </p>
            <div className="hero-actions" data-reveal style={{ ...delay(300), marginTop: 0 }}>
              <Link className="btn btn-primary" to="/app/map">Draw a Region {icons.arrow}</Link>
              <Link className="btn btn-outline" to="/login">Create Account</Link>
            </div>
          </div>
          <footer className="footer">
            <div className="footer-brand">
              <span className="brand"><span className="brand-mark">▲</span>EarthSentinel</span>
              <p>Evidence-driven environmental change investigation.</p>
            </div>
            <div className="footer-cols">
              <div><h4>Product</h4><a href="#features">Capabilities</a><Link to="/app">Control centre</Link></div>
              <div><h4>Data</h4><a href="https://hls.gsfc.nasa.gov/">NASA HLS</a><a href="https://www.gbif.org/">GBIF</a></div>
              <div><h4>Developers</h4><a href="/api/v1/docs">API docs</a></div>
            </div>
          </footer>
          <div className="copyright">© {new Date().getFullYear()} EarthSentinel — research software.</div>
        </section>
      </div>
    </div>
  );
}
