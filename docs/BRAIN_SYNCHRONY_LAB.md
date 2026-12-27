# Two-Person Brain Proximity & Synchrony Lab

A research-oriented simulation module for the APM Oyo Youths project. It models *measured or hypothetical interpersonal synchrony*; it does not connect brains, transfer neural electricity, or establish that physical closeness increases intelligence.

## Scientific framing
- Human brains generate electrical activity internally. Standing near another person does not electrically join the brains.
- EEG measures scalp electrical potentials; it does not read thoughts. Signals are vulnerable to movement, muscle, eye and environmental artefacts.
- Interpersonal neural synchrony is a research construct that may be studied during shared tasks. Distance alone is not proof of synchrony or improved performance.
- The simulator's score is an explicitly illustrative heuristic, not a validated clinical or neuroscientific measure.
- Short, medium and long-term panels describe study windows, not predicted lasting brain changes. Longitudinal effects require repeated, consented measurements and a research protocol.
- No electrical stimulation, current injection, head-to-head wiring, implants or DIY stimulation instructions are included.

## What the first build contains
- Responsive frontend at `site/brain-sync/index.html`.
- Interactive model controls for head-to-head distance, orientation, lateral offset, shared attention, movement and task type.
- Separate functional-domain comparison for visual, auditory/language, motor, executive and affective regulation networks. These are *functional domains*, not claims that the same anatomical areas are physically moving closer.
- Short session / repeated-session / longitudinal interpretation panels.
- Optional session-summary save to `POST /api/brain-sync/sessions`; requires both participants' consent and configured Supabase/Postgres database.
- Health check at `GET /api/brain-sync/health`.

## Devices to prepare (measurement only)
1. Two compatible EEG headsets with research-grade export/API access (confirm electrode montage, sampling rate, SDK, raw-data export, battery and local availability).
2. Two wearable heart-rate/HRV sensors (optional physiological context; not a brain-power measure).
3. Two inertial measurement units or phones for head/body movement and orientation.
4. A distance sensor or UWB ranging pair for separation (optional; calibrate and compare with tape-measured distances).
5. Two cameras only if consented video-based gaze/pose analysis is necessary; prefer on-device processing and do not retain identifiable video by default.
6. A laptop for synchronized acquisition, a stable clock/time-sync method, spare batteries, cleaning supplies and secure storage.
7. A non-invasive audio/task cue system (speaker/headphones) for standardized shared tasks.

**Do not buy electrical brain stimulators for this project.** No electrical stimulation is required or supported. Never connect electrodes or devices between participants' heads.

## What you need to supply
- Device makes/models and exact SDK/API documentation.
- Whether you want a controlled research study, classroom demonstration or public interactive exhibit.
- Participant age range and whether minors may participate (minors require guardian consent and an appropriate ethics/safeguarding process).
- Proposed shared tasks (conversation, coordinated rhythm, joint problem-solving, etc.).
- Who will supervise the study and the ethics/consent process.
- Whether you already have a Supabase/Render backend deployed and its public API base URL. Never send passwords, service-role keys or private tokens in chat.

## Before real participant testing
Obtain institutional ethics review where applicable, informed consent from each participant, a privacy/data-retention plan, electrical/device safety review, calibrated equipment, a written protocol and an adverse-event/contact procedure. This software is not a medical device and is not for diagnosis or treatment.

## API storage policy
Only participant codes and session-level summary values are stored. Do not upload names, contact details, raw EEG, raw audio, raw video or inferred mental states. The API rejects sessions unless both consent flags are true.
