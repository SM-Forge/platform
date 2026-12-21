{{/* Environments of this project that this cluster hosts. */}}
{{- define "baseline.envs" -}}
{{- $out := list -}}
{{- range .Values.environments -}}
{{- if has . $.Values.cluster.environments -}}{{- $out = append $out . -}}{{- end -}}
{{- end -}}
{{- toJson $out -}}
{{- end }}
