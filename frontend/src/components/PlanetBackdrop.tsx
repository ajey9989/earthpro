import { useEffect, useRef } from "react";

/** The landing-page globe as a decorative background. three.js loads only when shown. */
export default function PlanetBackdrop() {
  const canvas = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    let dispose: (() => void) | undefined;
    let cancelled = false;
    void import("../landing/planetScene").then(({ mountPlanet }) => {
      if (!cancelled) dispose = mountPlanet(canvas.current!);
    });
    return () => {
      cancelled = true;
      dispose?.();
    };
  }, []);
  return <canvas ref={canvas} className="planet-canvas" aria-hidden="true" />;
}
