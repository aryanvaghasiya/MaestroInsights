# MaestroInsights Roadmap

## Product Thesis

MaestroInsights should not be "an LLM that comments on MIDI." The strongest version is a traditional music information retrieval app with a modern interface and AI commentary layered on top.

The core loop remains:

```text
Upload MIDI -> parse it -> visualize it -> extract interpretable features -> classify genre -> generate grounded commentary
```

## Midiexplorer-Informed Label Strategy

The genre plan is now concrete:

- Use Midiexplorer `genre.tsv` as the primary song-level label source. It maps `Artist/Title` to raw genre names.
- Collapse raw genres into a smaller taxonomy before training. The raw label space is too fragmented for a strong first model.
- Use `lakh_playlist/playlists/*.txt` as weak artist-level metadata. The Midiexplorer readme says these artist folders are useful but not exact, and artists may appear in multiple genre files.
- Use `melody.txt` later for supervised melody-channel detection.
- Keep source provenance on derived labels so the app can distinguish exact song labels from weak artist labels.

Recommended broad classes:

- `pop`
- `rock`
- `jazz`
- `classical`
- `electronic`
- `hip_hop_rnb`
- `country_folk`
- `latin_world`
- `metal_punk`
- `reggae`
- `other`

## Phase 0: Project Setup

Goal: get a running skeleton with a real backend contract.

Deliverables:

- `backend/` FastAPI service
- `frontend/` React dashboard
- shared API response shape for analysis
- Docker-ready layout
- basic tests for non-I/O logic
- scripts for Midiexplorer label preparation

Done when:

- backend health endpoint works
- upload endpoint accepts `.mid` and `.midi`
- frontend can upload a file and render returned notes
- tests cover taxonomy mapping and MIDI parsing basics

## Phase 1: MIDI Parsing And Feature Extraction

Goal: turn raw MIDI into structured musical telemetry.

MVP backend features:

- duration
- tempo estimate
- instrument/channel count
- note count
- pitch mean/std/range
- velocity mean/std
- note density
- polyphony estimate
- pitch-class histogram
- pitch-class entropy and perplexity
- simple key estimate using pitch-class profiles
- chord timeline from pitch-class sets per beat
- per-channel summaries

Midiexplorer-inspired additions:

- rhythm-pattern count
- velocity map over time
- key stability timeline
- melody-channel probability
- drum groove fingerprint

Done when:

- valid MIDI files parse reliably
- corrupt files fail with a clear error
- frontend receives enough note data for a piano roll
- returned features are deterministic

## Phase 2: Visualizer And Playback

Goal: make the app feel alive and inspectable.

Frontend tasks:

- drag-and-drop upload
- canvas-based piano roll
- play/pause/seek state
- active playhead
- stat panels for extracted features
- chord/key strip
- channel summary table

Implementation notes:

- use `requestAnimationFrame` for the playback loop
- precompute note rectangles
- keep playback state separate from fetched analysis data
- prioritize readability over visual spectacle

Done when:

- piano roll is clear on desktop and mobile
- current-time playhead works
- user can connect visual structure to extracted statistics

## Phase 3: Classical Genre Classifier

Goal: make genre prediction deterministic and defensible.

Training plan:

1. Generate broad labels from Midiexplorer `genre.tsv`.
2. Match labels to local Clean Lakh MIDI paths.
3. Extract feature vectors with the backend feature service.
4. Train a baseline `LogisticRegression` or `RandomForestClassifier`.
5. Evaluate with macro F1, confusion matrix, and per-class support.
6. Serialize the model with `joblib`.

Good first features:

- tempo
- note density
- pitch mean/std/range
- velocity mean/std
- instrument/channel count
- pitch-class histogram
- pitch-class entropy/perplexity
- key estimate confidence
- chord type frequencies
- drum presence

Done when:

- model predicts broad genre on unseen files
- API returns top label and confidence
- response includes "model not trained" when no model artifact exists

## Phase 4: Rule-Based And AI Analysis

Goal: generate commentary grounded in extracted features.

Stage A: rule-based analysis

- tempo observations
- density observations
- pitch range observations
- velocity/expression observations
- key and chord observations
- uncertainty notes

Stage B: LLM analysis

- feed only extracted facts and model outputs
- ask for concise, structured musical commentary
- include limitations
- trace prompt version and latency

Done when:

- every upload gets useful deterministic analysis
- LLM commentary is additive, not the only source of value

## Phase 5: Timeline-Aware Analysis

Goal: make insights sync to music.

Segment logic:

- split into fixed windows first
- compute note density and velocity per window
- label windows as intro, sparse, dense, peak, transition, outro
- later use novelty/change-point detection

UI behavior:

- active segment highlights during playback
- clicking a segment seeks to that point
- analysis panel references current segment

Done when:

- report feels connected to the piano roll
- segment labels update as playback moves

## Phase 6: Observability

Goal: make debugging and performance visible.

Track:

- request ID
- file size
- parse time
- feature extraction time
- prediction time
- insight generation time
- total latency
- parse success/failure
- prompt version

Optional later:

- Langfuse tracing
- model/prompt comparison dashboards
- structured error reporting

## Phase 7: Persistence And History

Goal: make it feel like a real product.

Store:

- upload metadata
- extracted features
- predicted labels
- generated analysis
- timestamps
- model/prompt versions

Start with SQLite, then move to PostgreSQL for deployment.

## Phase 8: Polish And Deployment

Goal: make it portfolio-ready.

Polish:

- loading states
- clear error messages
- responsive dashboard layout
- accessible controls
- export analysis as Markdown
- compact but rich visual hierarchy

Deployment:

- Docker Compose for local services
- reverse proxy later if needed
- upload limits
- CORS hardening
- production environment config

## Suggested Build Order

1. MIDI upload and parsing
2. Piano roll visualization
3. Feature/stat panels
4. Rule-based commentary
5. Midiexplorer label preparation
6. Classical genre model
7. Chord/key/groove timelines
8. LLM commentary
9. Persistence, tracing, deployment

## Current Sprint

Build a thin but working product slice:

- backend `/api/analyze` endpoint
- pure-Python MIDI parser
- feature extraction
- rule-based insights
- upload UI
- canvas piano roll
- stat/chord/key panels
- genre label preparation script

## Immediate Next Step

Use the local dataset paths to train the first genre model:

```text
/home/aryan/Downloads/clean_midi
/home/aryan/Downloads/midiexplorer
```

Commands:

```bash
make labels
make manifest
make features
make train-quick
```

`make features` intentionally limits extraction to 120 files per class for a quick first model. Once the quick model works in the UI, run full feature extraction without `--limit-per-class`.
