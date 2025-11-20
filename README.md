# GCP Alert Framework

A complete Cloud Build + Python automation framework for managing Google Cloud Monitoring notification channels and alert policies. This framework provides idempotent deployment of monitoring resources with support for environment-specific configurations.

## Features

- **Idempotent Deployment**: Automatically creates or updates notification channels and alert policies by display name
- **Environment Variable Substitution**: Support for placeholders like `${WEBHOOK_URL}` in YAML configurations
- **Secret Manager Integration**: Securely retrieve webhook URLs from Google Secret Manager
- **Comprehensive Alert Policies**: Pre-configured alerts for 8 GCP services
- **Cloud Build Integration**: Automated deployment via Cloud Build triggers

## Supported Services

The framework includes alert policies for:

- **Pub/Sub**: Undelivered messages monitoring
- **Cloud Spanner**: High CPU utilization alerts
- **Cloud Storage**: 4xx error rate tracking
- **BigQuery**: Job failure monitoring
- **Cloud Composer (Airflow)**: Task failure alerts
- **Dataflow**: Job failure detection
- **Cloud Run**: Error rate monitoring
- **Cloud Scheduler**: Missed job run alerts

## Quick Start

### Prerequisites

- GCP project with Cloud Build API enabled
- Appropriate IAM permissions:
  - `monitoring.notificationChannels.create/update/list`
  - `monitoring.alertPolicies.create/update/list`
  - `secretmanager.versions.access` (if using Secret Manager)

### Configuration

1. **Update Notification Channels**: Edit `policies/notification_channels.yaml`
   ```yaml
   notificationChannels:
     - displayName: "Email - Alert Admin"
       type: "email"
       labels:
         email_address: "your-email@example.com"
   ```

2. **Customize Alert Policies**: Modify YAML files in `policies/policies/` directory to match your requirements

3. **Configure Webhook URL** (Optional):
   - Store webhook URL in Secret Manager: `gcloud secrets create webhook-url --data-file=-`
   - Or use direct substitution in Cloud Build trigger

### Deploy via Cloud Build

#### Option 1: Using Direct Webhook URL

```bash
gcloud builds submit \
  --config=cloudbuild.yaml \
  --substitutions=_TARGET_PROJECT=your-project-id,_WEBHOOK_URL=https://your-webhook.example.com
```

#### Option 2: Using Secret Manager

```bash
gcloud builds submit \
  --config=cloudbuild.yaml \
  --substitutions=_TARGET_PROJECT=your-project-id,_WEBHOOK_SECRET=projects/your-project-id/secrets/webhook-url/versions/latest
```

### Set Up Cloud Build Trigger

Create a Cloud Build trigger to automate deployments:

```bash
gcloud builds triggers create github \
  --repo-name=gcp-alert-framework \
  --repo-owner=your-github-username \
  --branch-pattern="^main$" \
  --build-config=cloudbuild.yaml \
  --substitutions=_TARGET_PROJECT=your-project-id,_WEBHOOK_SECRET=projects/your-project-id/secrets/webhook-url/versions/latest
```

## Local Development and Testing

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Set Environment Variables

```bash
export TARGET_PROJECT=your-project-id
export WEBHOOK_URL=https://your-webhook.example.com  # Optional
```

### Run Deployment Locally

```bash
python scripts/deploy.py
```

### Test Individual Components

```python
# Test notification channel deployment
from scripts.monitoring_client import MonitoringClient

client = MonitoringClient("your-project-id")
channels = client.list_notification_channels()
print(f"Found {len(channels)} notification channels")
```

## Project Structure

```
.
├── cloudbuild.yaml                          # Cloud Build configuration
├── requirements.txt                         # Python dependencies
├── README.md                               # This file
├── .gitignore                              # Git ignore patterns
├── scripts/
│   ├── monitoring_client.py                # Google Cloud Monitoring API wrapper
│   └── deploy.py                           # Deployment orchestration script
└── policies/
    ├── notification_channels.yaml          # Notification channel definitions
    └── policies/                           # Alert policy definitions
        ├── pubsub_undelivered.yaml
        ├── spanner_high_cpu.yaml
        ├── storage_4xx_errors.yaml
        ├── bigquery_job_failures.yaml
        ├── airflow_task_failures.yaml
        ├── dataflow_job_failures.yaml
        ├── cloudrun_error_rate.yaml
        └── cloudscheduler_missed_runs.yaml
```

## How It Works

### Idempotent Deployment

The deployment script ensures idempotency by:

1. **Notification Channels**: Searches for existing channels by `displayName`
   - If found: Updates the existing channel
   - If not found: Creates a new channel

2. **Alert Policies**: Searches for existing policies by `displayName`
   - If found: Updates (patches) the existing policy
   - If not found: Creates a new policy

### Environment Variable Substitution

The framework supports placeholder substitution in YAML files:

```yaml
labels:
  url: "${WEBHOOK_URL}"  # Replaced at deployment time
```

Substitution sources (in priority order):
1. Direct `_WEBHOOK_URL` substitution
2. Secret Manager via `_WEBHOOK_SECRET`
3. Environment variables

### Notification Channel Resolution

Alert policies reference notification channels by display name:

```yaml
notificationChannels:
  - "Email - Alert Admin"
  - "Webhook - External Alerting"
```

The deployment script automatically resolves these to resource names during deployment.

## Security Considerations

### Secrets Management

**DO NOT** commit sensitive data to the repository:
- ❌ Never commit actual webhook URLs, API keys, or credentials
- ✅ Use placeholders like `${WEBHOOK_URL}` in YAML files
- ✅ Store secrets in Google Secret Manager
- ✅ Use Cloud Build substitutions for secure injection

### IAM Permissions

Grant the Cloud Build service account minimal required permissions:

```bash
# Monitoring permissions
gcloud projects add-iam-policy-binding YOUR_PROJECT_ID \
  --member="serviceAccount:PROJECT_NUMBER@cloudbuild.gserviceaccount.com" \
  --role="roles/monitoring.alertPolicyEditor"

gcloud projects add-iam-policy-binding YOUR_PROJECT_ID \
  --member="serviceAccount:PROJECT_NUMBER@cloudbuild.gserviceaccount.com" \
  --role="roles/monitoring.notificationChannelEditor"

# Secret Manager permissions (if using secrets)
gcloud projects add-iam-policy-binding YOUR_PROJECT_ID \
  --member="serviceAccount:PROJECT_NUMBER@cloudbuild.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

### Application Default Credentials

The scripts use Application Default Credentials (ADC):
- **Cloud Build**: Automatically uses Cloud Build service account
- **Local Development**: Uses your authenticated `gcloud` credentials

Authenticate locally:
```bash
gcloud auth application-default login
```

## Customization

### Adding New Alert Policies

1. Create a new YAML file in `policies/policies/`:
   ```yaml
   displayName: "My Custom Alert"
   conditions:
     - displayName: "Custom condition"
       conditionThreshold:
         filter: 'resource.type="..." AND metric.type="..."'
         comparison: "COMPARISON_GT"
         thresholdValue: 100
   notificationChannels:
     - "Email - Alert Admin"
   ```

2. Deploy:
   ```bash
   python scripts/deploy.py
   ```

### Modifying Thresholds

Edit the respective policy YAML file and update `thresholdValue`:

```yaml
conditionThreshold:
  thresholdValue: 1000  # Adjust this value
```

### Adding Notification Channels

Add new entries to `policies/notification_channels.yaml`:

```yaml
notificationChannels:
  - displayName: "PagerDuty Integration"
    type: "pagerduty"
    labels:
      service_key: "${PAGERDUTY_KEY}"
```

## Troubleshooting

### Common Issues

**Issue**: `TARGET_PROJECT environment variable is required`
- **Solution**: Set `_TARGET_PROJECT` substitution in Cloud Build or `TARGET_PROJECT` environment variable locally

**Issue**: `Webhook notifications will not work`
- **Solution**: This is a warning. Set `_WEBHOOK_URL` or `_WEBHOOK_SECRET` if you need webhook notifications

**Issue**: `Error creating/updating policy`
- **Solution**: Check that the metric filter is valid for your GCP project. Some metrics may not be available if the service is not in use.

### Enable Debug Logging

Modify `scripts/deploy.py` to enable debug logging:

```python
logging.basicConfig(level=logging.DEBUG)
```

## Contributing

Contributions are welcome! Please follow these guidelines:

1. Add tests for new features
2. Update documentation
3. Follow existing code style
4. Use meaningful commit messages

## License

This project is provided as-is for use in managing GCP monitoring resources.

## Support

For issues and questions:
- Check the troubleshooting section
- Review GCP Monitoring documentation: https://cloud.google.com/monitoring/docs
- Open an issue in the repository

## References

- [Cloud Monitoring API](https://cloud.google.com/monitoring/api/v3)
- [Cloud Build Documentation](https://cloud.google.com/build/docs)
- [Secret Manager Documentation](https://cloud.google.com/secret-manager/docs)
- [Monitoring Query Language (MQL)](https://cloud.google.com/monitoring/mql)