#!/usr/bin/env bash
# Ejecutar una vez desde Cloud Shell con cuenta propietaria de NutriKids.
# No crea claves privadas; no modifica las reglas ni datos de Firestore.
set -euo pipefail
PROJECT='nutrikids-e03b8'
NUMBER='21479686888'
POOL='nk-panel-gh-v1'
PROVIDER='github-main'
SA_ID='nk-panel-sync'
SA="${SA_ID}@${PROJECT}.iam.gserviceaccount.com"
ROLE='nkPanelSnapshotV1'
CONDITION="assertion.repository_id == '1442267957' && assertion.repository_owner_id == '154029026' && assertion.ref == 'refs/heads/main' && assertion.workflow_ref == 'luchaneitor/NutriKids/.github/workflows/actualizar-panel.yml@refs/heads/main' && (assertion.event_name == 'schedule' || assertion.event_name == 'workflow_dispatch')"
MAPPING='google.subject=assertion.sub,attribute.repository_id=assertion.repository_id'
PERMS='datastore.entities.get,datastore.entities.list,datastore.entities.create,datastore.entities.update'
echo 'NutriKids: configuración de identidad federada para el panel.'
# Verificar identidad del proyecto: no configurar accidentalmente otro proyecto.
ACTUAL="$(gcloud projects describe "$PROJECT" --format='value(projectNumber)')"
if [[ "$ACTUAL" != "$NUMBER" ]]; then echo 'El número del proyecto no coincide. No se realizaron cambios.' >&2; exit 1; fi
gcloud services enable iam.googleapis.com iamcredentials.googleapis.com sts.googleapis.com --project="$PROJECT" --quiet
if ! gcloud iam service-accounts describe "$SA" --project="$PROJECT" >/dev/null 2>&1; then
  gcloud iam service-accounts create "$SA_ID" --display-name='NutriKids estadísticas GitHub' --project="$PROJECT" --quiet
fi
# Rol de datos limitado: sin delete, sin IAM, sin Auth, sin cambios de reglas.
if ! gcloud iam roles describe "$ROLE" --project="$PROJECT" >/dev/null 2>&1; then
  gcloud iam roles create "$ROLE" --project="$PROJECT" --title='NutriKids generar estadísticas' --description='Leer documentos y crear/actualizar la instantánea; sin borrar.' --permissions="$PERMS" --stage=GA --quiet
else
  gcloud iam roles update "$ROLE" --project="$PROJECT" --permissions="$PERMS" --stage=GA --quiet
fi
gcloud projects add-iam-policy-binding "$PROJECT" --member="serviceAccount:$SA" --role="projects/$PROJECT/roles/$ROLE" --condition=None --quiet >/dev/null
if ! gcloud iam workload-identity-pools describe "$POOL" --project="$PROJECT" --location=global >/dev/null 2>&1; then
  gcloud iam workload-identity-pools create "$POOL" --project="$PROJECT" --location=global --display-name='NutriKids GitHub panel' --quiet
fi
if ! gcloud iam workload-identity-pools providers describe "$PROVIDER" --project="$PROJECT" --location=global --workload-identity-pool="$POOL" >/dev/null 2>&1; then
  gcloud iam workload-identity-pools providers create-oidc "$PROVIDER" --project="$PROJECT" --location=global --workload-identity-pool="$POOL" --issuer-uri='https://token.actions.githubusercontent.com' --attribute-mapping="$MAPPING" --attribute-condition="$CONDITION" --display-name='NutriKids main workflow' --quiet
else
  gcloud iam workload-identity-pools providers update-oidc "$PROVIDER" --project="$PROJECT" --location=global --workload-identity-pool="$POOL" --issuer-uri='https://token.actions.githubusercontent.com' --attribute-mapping="$MAPPING" --attribute-condition="$CONDITION" --quiet
fi
MEMBER="principalSet://iam.googleapis.com/projects/$NUMBER/locations/global/workloadIdentityPools/$POOL/attribute.repository_id/1442267957"
gcloud iam service-accounts add-iam-policy-binding "$SA" --project="$PROJECT" --role='roles/iam.workloadIdentityUser' --member="$MEMBER" --quiet >/dev/null
echo 'Identidad federada configurada. Espera hasta 5 minutos para propagación.'
echo 'Puedes ejecutar el flujo en https://github.com/luchaneitor/NutriKids/actions/workflows/actualizar-panel.yml'
echo 'No se han creado claves privadas ni habilitado facturación.'
echo 'Generando la primera instantánea con tu sesión de Cloud Shell...'
python3 "$(dirname "$0")/actualizar_panel.py"
