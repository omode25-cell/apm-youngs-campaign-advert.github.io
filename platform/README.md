# Youth Civic Platform API foundation

Node.js 20+ / Express API using Firebase Admin and Firestore. Run npm install and npm start from this directory after configuring Application Default Credentials. Never commit service-account JSON.

Routes: GET /healthz, GET /api/config, POST /api/registrations, POST /api/civic-assessments, GET /api/admin/overview, GET /api/admin/registrations, PATCH /api/admin/registrations/:id/status.

Registration and civic learning are disabled unless REGISTRATION_ENABLED=true and CIVIC_LEARNING_ENABLED=true are set after client approval. Admin routes require a Firebase ID token and an allowlisted email or admin custom claim.

Civic-learning answers are aggregate-only and never tied to participant identity. This is not official government KYC or a substitute for privacy/legal review, security testing or load testing.
