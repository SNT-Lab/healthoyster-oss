resource "google_monitoring_alert_policy" "high_error_rate" {
  display_name = "Healthoyster ${var.env}: High Error Rate"
  project      = var.project_id

  conditions {
    display_name = "Cloud Run 5xx error rate > 5%"
    condition_threshold {
      filter          = "resource.type = \"cloud_run_revision\" AND metric.type = \"run.googleapis.com/request_count\" AND metric.labels.response_code_class = \"5xx\""
      comparison      = "COMPARISON_GT"
      threshold_value = 5
      duration        = "300s"
      aggregations {
        alignment_period   = "60s"
        per_series_aligner = "ALIGN_RATE"
      }
    }
  }

  combiner = "OR"

  notification_channels = []
}

resource "google_monitoring_alert_policy" "high_latency" {
  display_name = "Healthoyster ${var.env}: High Latency"
  project      = var.project_id

  conditions {
    display_name = "Cloud Run p99 latency > 5s"
    condition_threshold {
      filter          = "resource.type = \"cloud_run_revision\" AND metric.type = \"run.googleapis.com/request_latencies\""
      comparison      = "COMPARISON_GT"
      threshold_value = 5000
      duration        = "300s"
      aggregations {
        alignment_period   = "60s"
        per_series_aligner = "ALIGN_PERCENTILE_99"
      }
    }
  }

  combiner = "OR"

  notification_channels = []
}

resource "google_logging_metric" "audit_log_writes" {
  name    = "healthoyster-${var.env}-audit-log-writes"
  project = var.project_id
  filter  = "resource.type=\"cloud_run_revision\" AND textPayload=~\"Audit log:\""

  metric_descriptor {
    metric_kind = "DELTA"
    value_type  = "INT64"
    unit        = "1"
  }
}

variable "project_id" { type = string }
variable "env" { type = string }
variable "api_service_name" { type = string }
variable "agent_runner_service_name" { type = string }
variable "compliance_service_name" { type = string }
variable "ui_service_name" { type = string }
