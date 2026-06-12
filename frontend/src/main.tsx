import React, { useEffect, useMemo, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";

type MidiNote = {
  channel: number;
  program: number;
  pitch: number;
  velocity: number;
  start: number;
  end: number;
};

type AnalysisResponse = {
  request_id: string;
  filename: string;
  file_size_bytes: number;
  features: Record<string, any>;
  notes: MidiNote[];
  channels: Array<Record<string, any>>;
  chords: Array<{ beat: number; time: number; chord: string }>;
  segments: Array<Record<string, any>>;
  genre_prediction: Record<string, any>;
  analysis: {
    title: string;
    summary: string;
    observations: string[];
    limitations: string[];
  };
  timings_ms: Record<string, number>;
};

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8001";

function App() {
  const [analysis, setAnalysis] = useState<AnalysisResponse | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [playing, setPlaying] = useState(false);
  const startedAt = useRef<number | null>(null);
  const pausedAt = useRef(0);
  const audioContextRef = useRef<AudioContext | null>(null);
  const activeOscillatorsRef = useRef<OscillatorNode[]>([]);
  const activeGainsRef = useRef<GainNode[]>([]);
  const scheduledNotesRef = useRef<Set<string>>(new Set());

  function ensureAudioContext() {
    const AudioCtx = window.AudioContext || (window as Window & { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
    if (!AudioCtx) return null;

    if (!audioContextRef.current) {
      audioContextRef.current = new AudioCtx();
    }

    if (audioContextRef.current.state === "suspended") {
      void audioContextRef.current.resume();
    }

    return audioContextRef.current;
  }

  function stopAudio() {
    activeOscillatorsRef.current.forEach((oscillator) => {
      try {
        oscillator.stop();
      } catch {
        // ignore already-stopped oscillators
      }
    });
    activeOscillatorsRef.current = [];
    activeGainsRef.current = [];
  }

  function playNote(note: MidiNote) {
    const context = ensureAudioContext();
    if (!context) return;

    const frequency = 440 * 2 ** ((note.pitch - 69) / 12);
    const attack = 0.01;
    const release = Math.max(0.05, note.end - note.start);
    const now = context.currentTime;

    const oscillator = context.createOscillator();
    const gain = context.createGain();

    oscillator.type = note.channel % 2 === 0 ? "sine" : "triangle";
    oscillator.frequency.setValueAtTime(frequency, now);

    gain.gain.setValueAtTime(0.0001, now);
    gain.gain.exponentialRampToValueAtTime(Math.min(0.12, 0.03 + (note.velocity / 255) * 0.08), now + attack);
    gain.gain.exponentialRampToValueAtTime(0.0001, now + release + 0.02);

    oscillator.connect(gain);
    gain.connect(context.destination);

    oscillator.start(now);
    oscillator.stop(now + release + 0.02);

    activeOscillatorsRef.current.push(oscillator);
    activeGainsRef.current.push(gain);

    oscillator.onended = () => {
      activeOscillatorsRef.current = activeOscillatorsRef.current.filter((item) => item !== oscillator);
      activeGainsRef.current = activeGainsRef.current.filter((item) => item !== gain);
    };
  }

  useEffect(() => {
    if (!playing || !analysis) return;

    let frame = 0;
    const tick = (now: number) => {
      if (startedAt.current === null) {
        startedAt.current = now - pausedAt.current * 1000;
      }
      const elapsed = (now - startedAt.current) / 1000;
      if (elapsed >= analysis.features.duration_seconds) {
        setCurrentTime(analysis.features.duration_seconds);
        setPlaying(false);
        pausedAt.current = 0;
        startedAt.current = null;
        scheduledNotesRef.current.clear();
        stopAudio();
        return;
      }

      setCurrentTime(elapsed);
      pausedAt.current = elapsed;

      for (const note of analysis.notes) {
        const key = `${note.start}-${note.end}-${note.pitch}-${note.channel}`;
        if (note.start <= elapsed + 0.05 && note.end > elapsed && !scheduledNotesRef.current.has(key)) {
          scheduledNotesRef.current.add(key);
          playNote(note);
        }
      }

      frame = requestAnimationFrame(tick);
    };

    frame = requestAnimationFrame(tick);
    return () => {
      cancelAnimationFrame(frame);
      scheduledNotesRef.current.clear();
    };
  }, [playing, analysis]);

  const activeSegment = useMemo(() => {
    if (!analysis) return null;
    return analysis.segments.find((segment: Record<string, any>) => currentTime >= segment.start && currentTime < segment.end) ?? null;
  }, [analysis, currentTime]);

  async function upload(file: File) {
    setError("");
    setLoading(true);
    setPlaying(false);
    setCurrentTime(0);
    pausedAt.current = 0;
    startedAt.current = null;

    const body = new FormData();
    body.append("file", file);

    try {
      const response = await fetch(`${API_BASE_URL}/api/analyze`, {
        method: "POST",
        body
      });
      const payload = await response.json();
      if (!response.ok) {
        throw new Error(payload.detail ?? "Analysis failed.");
      }
      setAnalysis(payload);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Analysis failed.");
      setAnalysis(null);
    } finally {
      setLoading(false);
    }
  }

  function togglePlayback() {
    if (!analysis) return;
    setPlaying((value: boolean) => {
      if (value) {
        startedAt.current = null;
        scheduledNotesRef.current.clear();
        stopAudio();
        return false;
      }

      ensureAudioContext();
      scheduledNotesRef.current.clear();
      return true;
    });
  }

  function seek(value: number) {
    setCurrentTime(value);
    pausedAt.current = value;
    startedAt.current = null;
    scheduledNotesRef.current.clear();
    stopAudio();
  }

  return (
    <main className="app-shell">
      <section className="topbar">
        <div>
          <h1>MaestroInsights</h1>
          <p>MIDI structure, genre signals, and grounded musical analysis.</p>
        </div>
        <UploadControl loading={loading} onUpload={upload} />
      </section>

      {error && <div className="error">{error}</div>}

      <section className="workspace">
        <div className="primary-pane">
          <Transport
            analysis={analysis}
            currentTime={currentTime}
            playing={playing}
            onToggle={togglePlayback}
            onSeek={seek}
          />
          <PianoRoll notes={analysis?.notes ?? []} duration={analysis?.features.duration_seconds ?? 0} currentTime={currentTime} />
          <SegmentStrip segments={analysis?.segments ?? []} activeSegment={activeSegment} onSeek={seek} />
        </div>

        <aside className="side-pane">
          <StatsPanel analysis={analysis} />
          <InsightPanel analysis={analysis} />
        </aside>
      </section>

      <section className="lower-grid">
        <ChannelTable channels={analysis?.channels ?? []} />
        <ChordPanel chords={analysis?.chords ?? []} />
      </section>
    </main>
  );
}

function UploadControl({ loading, onUpload }: { loading: boolean; onUpload: (file: File) => void }) {
  const inputRef = useRef<HTMLInputElement | null>(null);

  return (
    <div
      className="upload-zone"
      onDragOver={(event) => event.preventDefault()}
      onDrop={(event) => {
        event.preventDefault();
        const file = event.dataTransfer.files.item(0);
        if (file) onUpload(file);
      }}
    >
      <input
        ref={inputRef}
        type="file"
        accept=".mid,.midi"
        onChange={(event) => {
          const file = event.target.files?.item(0);
          if (file) onUpload(file);
        }}
      />
      <button type="button" onClick={() => inputRef.current?.click()} disabled={loading}>
        {loading ? "Analyzing..." : "Upload MIDI"}
      </button>
      <span>Drop `.mid` / `.midi` here</span>
    </div>
  );
}

function Transport({
  analysis,
  currentTime,
  playing,
  onToggle,
  onSeek
}: {
  analysis: AnalysisResponse | null;
  currentTime: number;
  playing: boolean;
  onToggle: () => void;
  onSeek: (value: number) => void;
}) {
  const duration = analysis?.features.duration_seconds ?? 0;
  return (
    <div className="transport">
      <button type="button" onClick={onToggle} disabled={!analysis}>
        {playing ? "Pause" : "Play"}
      </button>
      <input
        type="range"
        min="0"
        max={duration || 1}
        step="0.05"
        value={Math.min(currentTime, duration || 0)}
        disabled={!analysis}
        onChange={(event) => onSeek(Number(event.target.value))}
      />
      <span>
        {formatTime(currentTime)} / {formatTime(duration)}
      </span>
    </div>
  );
}

function PianoRoll({ notes, duration, currentTime }: { notes: MidiNote[]; duration: number; currentTime: number }) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const context = canvas.getContext("2d");
    if (!context) return;

    const rect = canvas.getBoundingClientRect();
    const ratio = window.devicePixelRatio || 1;
    canvas.width = Math.max(1, Math.floor(rect.width * ratio));
    canvas.height = Math.max(1, Math.floor(rect.height * ratio));
    context.scale(ratio, ratio);

    context.fillStyle = "#101418";
    context.fillRect(0, 0, rect.width, rect.height);

    if (!notes.length || !duration) {
      context.fillStyle = "#7d8790";
      context.font = "14px system-ui";
      context.fillText("Upload a MIDI file to render the piano roll.", 24, 44);
      return;
    }

    const minPitch = Math.min(...notes.map((note) => note.pitch));
    const maxPitch = Math.max(...notes.map((note) => note.pitch));
    const pitchSpan = Math.max(1, maxPitch - minPitch + 1);

    context.strokeStyle = "#202932";
    context.lineWidth = 1;
    for (let i = 0; i <= 8; i += 1) {
      const x = (rect.width / 8) * i;
      context.beginPath();
      context.moveTo(x, 0);
      context.lineTo(x, rect.height);
      context.stroke();
    }

    for (const note of notes) {
      const x = (note.start / duration) * rect.width;
      const width = Math.max(1.5, ((note.end - note.start) / duration) * rect.width);
      const y = rect.height - ((note.pitch - minPitch + 1) / pitchSpan) * rect.height;
      const height = Math.max(2, rect.height / pitchSpan);
      const hue = (note.channel * 33) % 360;
      context.fillStyle = `hsl(${hue} 70% ${note.velocity > 90 ? "64%" : "54%"})`;
      context.fillRect(x, y, width, height);
    }

    const playheadX = (currentTime / duration) * rect.width;
    context.strokeStyle = "#f6c85f";
    context.lineWidth = 2;
    context.beginPath();
    context.moveTo(playheadX, 0);
    context.lineTo(playheadX, rect.height);
    context.stroke();
  }, [notes, duration, currentTime]);

  return <canvas className="piano-roll" ref={canvasRef} />;
}

function SegmentStrip({
  segments,
  activeSegment,
  onSeek
}: {
  segments: Array<Record<string, any>>;
  activeSegment: Record<string, any> | null;
  onSeek: (value: number) => void;
}) {
  return (
    <div className="segment-strip">
      {segments.length === 0 && <span className="empty-text">Segments appear after analysis.</span>}
      {segments.map((segment) => (
        <button
          key={`${segment.start}-${segment.label}`}
          type="button"
          className={activeSegment === segment ? "active" : ""}
          onClick={() => onSeek(segment.start)}
        >
          <strong>{segment.label.replace("_", " ")}</strong>
          <span>{formatTime(segment.start)}</span>
        </button>
      ))}
    </div>
  );
}

function StatsPanel({ analysis }: { analysis: AnalysisResponse | null }) {
  const features = analysis?.features;
  const prediction = analysis?.genre_prediction;
  return (
    <section className="panel">
      <h2>Telemetry</h2>
      {!features && <p className="empty-text">Awaiting MIDI analysis.</p>}
      {features && (
        <div className="metric-grid">
          <Metric label="Genre" value={prediction?.label ?? "untrained"} />
          <Metric label="Tempo" value={`${features.tempo_bpm} BPM`} />
          <Metric label="Duration" value={formatTime(features.duration_seconds)} />
          <Metric label="Notes" value={features.note_count} />
          <Metric label="Density" value={`${features.note_density_per_second}/s`} />
          <Metric label="Pitch range" value={features.pitch_range} />
          <Metric label="Velocity std" value={features.velocity_std} />
          <Metric label="Polyphony" value={features.polyphony_estimate} />
          <Metric label="Key" value={features.estimated_key.name} />
          <Metric label="P-class perplexity" value={features.pitch_class_perplexity} />
        </div>
      )}
    </section>
  );
}

function Metric({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="metric">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function InsightPanel({ analysis }: { analysis: AnalysisResponse | null }) {
  return (
    <section className="panel">
      <h2>Analysis</h2>
      {!analysis && <p className="empty-text">The report will be grounded in extracted MIDI features.</p>}
      {analysis && (
        <>
          <p className="summary">{analysis.analysis.summary}</p>
          <ul className="insight-list">
            {analysis.analysis.observations.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
          <div className="limitations">
            {analysis.analysis.limitations.map((item) => (
              <span key={item}>{item}</span>
            ))}
          </div>
        </>
      )}
    </section>
  );
}

function ChannelTable({ channels }: { channels: Array<Record<string, any>> }) {
  return (
    <section className="panel table-panel">
      <h2>Channels</h2>
      <table>
        <thead>
          <tr>
            <th>Ch</th>
            <th>Program</th>
            <th>Notes</th>
            <th>Pitch</th>
            <th>Velocity</th>
            <th>Spread</th>
          </tr>
        </thead>
        <tbody>
          {channels.map((channel) => (
            <tr key={channel.channel}>
              <td>{channel.channel}</td>
              <td>{channel.is_drum ? "Drums" : channel.program}</td>
              <td>{channel.note_count}</td>
              <td>{channel.pitch_range}</td>
              <td>{channel.velocity_mean}</td>
              <td>{channel.active_spread}</td>
            </tr>
          ))}
          {channels.length === 0 && (
            <tr>
              <td colSpan={6}>No channel data yet.</td>
            </tr>
          )}
        </tbody>
      </table>
    </section>
  );
}

function ChordPanel({ chords }: { chords: Array<{ beat: number; time: number; chord: string }> }) {
  return (
    <section className="panel chord-panel">
      <h2>Chord Timeline</h2>
      <div className="chord-list">
        {chords.slice(0, 80).map((chord) => (
          <span key={`${chord.beat}-${chord.chord}`}>
            {formatTime(chord.time)} {chord.chord}
          </span>
        ))}
        {chords.length === 0 && <span className="empty-text">Recognized chords appear here.</span>}
      </div>
    </section>
  );
}

function formatTime(value: number) {
  if (!Number.isFinite(value)) return "0:00";
  const minutes = Math.floor(value / 60);
  const seconds = Math.floor(value % 60)
    .toString()
    .padStart(2, "0");
  return `${minutes}:${seconds}`;
}

createRoot(document.getElementById("root") as HTMLElement).render(<App />);
