{{/*
Expand the name of the chart.
*/}}
{{- define "grc-portal.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Create a default fully qualified app name.
*/}}
{{- define "grc-portal.fullname" -}}
{{- if .Values.fullnameOverride }}
{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- $name := default .Chart.Name .Values.nameOverride }}
{{- if contains $name .Release.Name }}
{{- .Release.Name | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- printf "%s-%s" .Release.Name $name | trunc 63 | trimSuffix "-" }}
{{- end }}
{{- end }}
{{- end }}

{{/*
Create chart label.
*/}}
{{- define "grc-portal.chart" -}}
{{- printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Common labels.
*/}}
{{- define "grc-portal.labels" -}}
helm.sh/chart: {{ include "grc-portal.chart" . }}
{{ include "grc-portal.selectorLabels" . }}
{{- if .Chart.AppVersion }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
{{- end }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end }}

{{/*
Selector labels.
*/}}
{{- define "grc-portal.selectorLabels" -}}
app.kubernetes.io/name: {{ include "grc-portal.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}

{{/*
Service account name.
*/}}
{{- define "grc-portal.serviceAccountName" -}}
{{- if .Values.serviceAccount.create }}
{{- default (include "grc-portal.fullname" .) .Values.serviceAccount.name }}
{{- else }}
{{- default "default" .Values.serviceAccount.name }}
{{- end }}
{{- end }}

{{/*
Flask secret name.
*/}}
{{- define "grc-portal.secretName" -}}
{{- printf "%s-secret" (include "grc-portal.fullname" .) }}
{{- end }}

{{/*
Database credentials secret name.
*/}}
{{- define "grc-portal.dbSecretName" -}}
{{- if .Values.postgres.existingSecret }}
{{- .Values.postgres.existingSecret }}
{{- else }}
{{- printf "%s-db" (include "grc-portal.fullname" .) }}
{{- end }}
{{- end }}

{{/*
PVC name.
*/}}
{{- define "grc-portal.pvcName" -}}
{{- printf "%s-data" (include "grc-portal.fullname" .) }}
{{- end }}
