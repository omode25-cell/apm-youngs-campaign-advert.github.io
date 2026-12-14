param([Parameter(Mandatory=$true)][string]$ProjectId,[string]$Region="europe-west1")
$ErrorActionPreference="Stop"
gcloud config set project $ProjectId
gcloud services enable run.googleapis.com artifactregistry.googleapis.com cloudbuild.googleapis.com firestore.googleapis.com secretmanager.googleapis.com logging.googleapis.com monitoring.googleapis.com
gcloud artifacts repositories create youth-platform --repository-format=docker --location=$Region --description="Youth platform containers" 2>$null
gcloud builds submit ./platform --tag "$Region-docker.pkg.dev/$ProjectId/youth-platform/api:latest"
gcloud run deploy youth-civic-api --image "$Region-docker.pkg.dev/$ProjectId/youth-platform/api:latest" --region $Region --platform managed --allow-unauthenticated --min 0 --max 30 --concurrency 40 --memory 512Mi --cpu 1 --set-env-vars "NODE_ENV=production,REGISTRATION_ENABLED=false,CIVIC_LEARNING_ENABLED=false"
Write-Host "API deployed with collection disabled. Configure Firebase, Firestore IAM, CORS, admin access and client approval before enabling."
