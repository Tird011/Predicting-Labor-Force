import { useEffect, useRef, useState } from "react";
import { useTheme } from "@/lib/theme";

const VERTEX = `
attribute vec2 position;
void main() {
  gl_Position = vec4(position, 0.0, 1.0);
}
`;

const FRAGMENT = `
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
uniform vec2 resolution;
uniform float time;
uniform float xScale;
uniform float yScale;
uniform float distortion;
uniform float yOffset;
uniform float intensity;
uniform float light;
uniform vec3 colorA;
uniform vec3 colorB;
uniform vec3 colorC;
uniform vec3 background;

void main() {
  vec2 p = (gl_FragCoord.xy * 2.0 - resolution) / min(resolution.x, resolution.y);
  p.y += yOffset;

  float d = length(p) * distortion;

  float rx = p.x * (1.0 + d);
  float gx = p.x;
  float bx = p.x * (1.0 - d);

  float r = 0.05 / abs(p.y + sin((rx + time) * xScale) * yScale);
  float g = 0.05 / abs(p.y + sin((gx + time) * xScale) * yScale);
  float b = 0.05 / abs(p.y + sin((bx + time) * xScale) * yScale);

  vec3 glow = (r * colorA + g * colorB + b * colorC) * intensity;
  vec3 mapped = 1.0 - exp(-glow);

  float strength = max(mapped.r, max(mapped.g, mapped.b));
  vec3 tint = mapped / max(strength, 0.0001);
  vec3 lit = mix(background, tint, strength * 0.92);

  gl_FragColor = vec4(mix(background + mapped, lit, light), 1.0);
}
`;

const THEMES = {
  dark: {
    background: [0, 0, 0],
    colorA: [0.23, 0.62, 0.88],
    colorB: [0.62, 0.62, 0.66],
    colorC: [0.91, 0.32, 0.56],
    intensity: 0.9,
  },
  light: {
    background: [0.961, 0.961, 0.969],
    colorA: [0.12, 0.5, 0.82],
    colorB: [0.11, 0.11, 0.12],
    colorC: [0.84, 0.23, 0.48],
    intensity: 0.55,
  },
} as const;

const SETTINGS = { xScale: 1.0, yScale: 0.5, distortion: 0.11, yOffset: 0.18 };
const MAX_DPR = 1.5;

function compile(gl: WebGLRenderingContext, type: number, source: string) {
  const shader = gl.createShader(type)!;
  gl.shaderSource(shader, source);
  gl.compileShader(shader);
  if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
    const log = gl.getShaderInfoLog(shader);
    gl.deleteShader(shader);
    throw new Error(log ?? "shader failed to compile");
  }
  return shader;
}

export function ShaderBackground() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const { theme } = useTheme();
  const themeRef = useRef(theme);
  const [failed, setFailed] = useState(false);
  themeRef.current = theme;

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const gl = canvas.getContext("webgl", { antialias: false, alpha: false, powerPreference: "low-power" });
    if (!gl) {
      setFailed(true);
      return;
    }

    let program: WebGLProgram;
    try {
      program = gl.createProgram()!;
      gl.attachShader(program, compile(gl, gl.VERTEX_SHADER, VERTEX));
      gl.attachShader(program, compile(gl, gl.FRAGMENT_SHADER, FRAGMENT));
      gl.linkProgram(program);
      if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(program) ?? "link failed");
    } catch {
      setFailed(true);
      return;
    }
    gl.useProgram(program);

    const buffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    const position = gl.getAttribLocation(program, "position");
    gl.enableVertexAttribArray(position);
    gl.vertexAttribPointer(position, 2, gl.FLOAT, false, 0, 0);

    const u = (name: string) => gl.getUniformLocation(program, name);
    const uniforms = {
      resolution: u("resolution"), time: u("time"), xScale: u("xScale"), yScale: u("yScale"),
      distortion: u("distortion"), yOffset: u("yOffset"), intensity: u("intensity"), light: u("light"),
      colorA: u("colorA"), colorB: u("colorB"), colorC: u("colorC"), background: u("background"),
    };
    gl.uniform1f(uniforms.xScale, SETTINGS.xScale);
    gl.uniform1f(uniforms.yScale, SETTINGS.yScale);
    gl.uniform1f(uniforms.distortion, SETTINGS.distortion);
    gl.uniform1f(uniforms.yOffset, SETTINGS.yOffset);

    const resize = () => {
      const scale = Math.min(window.devicePixelRatio || 1, MAX_DPR);
      const width = Math.round(window.innerWidth * scale);
      const height = Math.round(window.innerHeight * scale);
      if (canvas.width !== width || canvas.height !== height) {
        canvas.width = width;
        canvas.height = height;
        gl.viewport(0, 0, width, height);
      }
      gl.uniform2f(uniforms.resolution, width, height);
    };

    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
    let frame = 0;
    let running = false;
    const start = performance.now();

    const draw = (now: number) => {
      const t = THEMES[themeRef.current];
      gl.uniform1f(uniforms.time, reduce.matches ? 1.4 : (now - start) / 1000 * 0.6);
      gl.uniform1f(uniforms.intensity, t.intensity);
      gl.uniform1f(uniforms.light, themeRef.current === "light" ? 1 : 0);
      gl.uniform3fv(uniforms.colorA, t.colorA);
      gl.uniform3fv(uniforms.colorB, t.colorB);
      gl.uniform3fv(uniforms.colorC, t.colorC);
      gl.uniform3fv(uniforms.background, t.background);
      gl.drawArrays(gl.TRIANGLES, 0, 6);
    };

    const loop = (now: number) => {
      draw(now);
      frame = requestAnimationFrame(loop);
    };

    const sync = () => {
      const shouldRun = !document.hidden && !reduce.matches;
      if (shouldRun && !running) {
        running = true;
        frame = requestAnimationFrame(loop);
      } else if (!shouldRun && running) {
        running = false;
        cancelAnimationFrame(frame);
      }
      if (!shouldRun) draw(performance.now());
    };

    resize();
    sync();
    const onResize = () => { resize(); if (!running) draw(performance.now()); };
    window.addEventListener("resize", onResize);
    document.addEventListener("visibilitychange", sync);
    reduce.addEventListener("change", sync);
    const redraw = () => { if (!running) draw(performance.now()); };
    window.addEventListener("trabaho:theme", redraw);

    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener("resize", onResize);
      document.removeEventListener("visibilitychange", sync);
      reduce.removeEventListener("change", sync);
      window.removeEventListener("trabaho:theme", redraw);
      gl.deleteBuffer(buffer);
      gl.deleteProgram(program);
    };
  }, []);

  useEffect(() => {
    window.dispatchEvent(new Event("trabaho:theme"));
  }, [theme]);

  return (
    <div aria-hidden className="pointer-events-none fixed inset-0 -z-10 overflow-hidden">
      {failed ? (
        <div className="absolute inset-0 bg-[radial-gradient(80%_50%_at_50%_62%,color-mix(in_oklab,var(--male)_22%,transparent),transparent_70%)]" />
      ) : (
        <canvas ref={canvasRef} className="shader-canvas absolute inset-0 h-full w-full" />
      )}
    </div>
  );
}
