#!/usr/bin/env python3
"""
Deployment Script for Google Cloud Monitoring

This script deploys notification channels and alert policies to Google Cloud Monitoring.
It supports environment variable substitution and retrieval of secrets from Secret Manager.
"""

import logging
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

import yaml

# Import Secret Manager for retrieving webhook URLs from secrets
try:
    from google.cloud import secretmanager
except ImportError:
    secretmanager = None

from monitoring_client import MonitoringClient

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DeploymentManager:
    """Manages deployment of monitoring resources."""

    def __init__(self, project_id: str, webhook_url: str = None):
        """
        Initialize the Deployment Manager.

        Args:
            project_id: The GCP project ID
            webhook_url: The webhook URL for notifications (optional)
        """
        self.project_id = project_id
        self.webhook_url = webhook_url
        self.client = MonitoringClient(project_id)
        self.channel_name_map = {}  # Maps display names to resource names
        
        logger.info(f"Initialized DeploymentManager for project: {project_id}")

    def substitute_placeholders(self, obj: Any) -> Any:
        """
        Recursively substitute environment placeholders in a data structure.

        Args:
            obj: The object to process (dict, list, str, or other)

        Returns:
            The object with placeholders substituted
        """
        if isinstance(obj, dict):
            return {key: self.substitute_placeholders(value) for key, value in obj.items()}
        elif isinstance(obj, list):
            return [self.substitute_placeholders(item) for item in obj]
        elif isinstance(obj, str):
            # Substitute ${VAR_NAME} with environment variables
            def replace_env(match):
                var_name = match.group(1)
                if var_name == 'WEBHOOK_URL' and self.webhook_url:
                    return self.webhook_url
                return os.environ.get(var_name, match.group(0))
            
            return re.sub(r'\$\{([^}]+)\}', replace_env, obj)
        else:
            return obj

    def load_yaml_file(self, file_path: Path) -> Dict[str, Any]:
        """
        Load and parse a YAML file with placeholder substitution.

        Args:
            file_path: Path to the YAML file

        Returns:
            Parsed YAML content with substitutions
        """
        try:
            with open(file_path, 'r') as f:
                content = yaml.safe_load(f)
            
            # Substitute placeholders
            content = self.substitute_placeholders(content)
            
            logger.info(f"Loaded configuration from: {file_path}")
            return content
            
        except Exception as e:
            logger.error(f"Error loading {file_path}: {e}")
            raise

    def deploy_notification_channels(self, channels_file: Path) -> None:
        """
        Deploy notification channels from a YAML file.

        Args:
            channels_file: Path to the notification channels YAML file
        """
        logger.info("=" * 60)
        logger.info("DEPLOYING NOTIFICATION CHANNELS")
        logger.info("=" * 60)
        
        config = self.load_yaml_file(channels_file)
        channels = config.get('notificationChannels', [])
        
        for channel_config in channels:
            display_name = channel_config.get('displayName')
            logger.info(f"Processing notification channel: {display_name}")
            
            try:
                channel_name = self.client.ensure_notification_channel(channel_config)
                self.channel_name_map[display_name] = channel_name
                logger.info(f"✓ Channel deployed: {display_name} -> {channel_name}")
            except Exception as e:
                logger.error(f"✗ Failed to deploy channel {display_name}: {e}")
                raise

    def resolve_notification_channels(self, policy_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Resolve notification channel references in a policy configuration.

        Args:
            policy_config: The policy configuration

        Returns:
            Policy configuration with resolved channel names
        """
        # Replace channel display names with resource names
        if 'notificationChannels' in policy_config:
            resolved_channels = []
            for channel_ref in policy_config['notificationChannels']:
                # Check if it's a display name reference
                if channel_ref in self.channel_name_map:
                    resolved_channels.append(self.channel_name_map[channel_ref])
                else:
                    # Already a resource name or invalid
                    resolved_channels.append(channel_ref)
            
            policy_config['notificationChannels'] = resolved_channels
        
        return policy_config

    def deploy_alert_policy(self, policy_file: Path) -> None:
        """
        Deploy an alert policy from a YAML file.

        Args:
            policy_file: Path to the alert policy YAML file
        """
        config = self.load_yaml_file(policy_file)
        
        # Support both single policy and list of policies
        policies = config if isinstance(config, list) else [config]
        
        for policy_config in policies:
            display_name = policy_config.get('displayName')
            logger.info(f"Processing alert policy: {display_name}")
            
            try:
                # Resolve notification channel references
                policy_config = self.resolve_notification_channels(policy_config)
                
                # Deploy the policy
                policy_name = self.client.ensure_alert_policy(policy_config)
                logger.info(f"✓ Policy deployed: {display_name} -> {policy_name}")
            except Exception as e:
                logger.error(f"✗ Failed to deploy policy {display_name}: {e}")
                raise

    def deploy_alert_policies(self, policies_dir: Path) -> None:
        """
        Deploy all alert policies from a directory.

        Args:
            policies_dir: Path to the directory containing policy YAML files
        """
        logger.info("=" * 60)
        logger.info("DEPLOYING ALERT POLICIES")
        logger.info("=" * 60)
        
        # Get all YAML files in the policies directory
        policy_files = sorted(policies_dir.glob('*.yaml')) + sorted(policies_dir.glob('*.yml'))
        
        if not policy_files:
            logger.warning(f"No policy files found in: {policies_dir}")
            return
        
        for policy_file in policy_files:
            logger.info(f"Deploying policy from: {policy_file.name}")
            self.deploy_alert_policy(policy_file)

    def run(self) -> None:
        """Execute the full deployment process."""
        logger.info("=" * 60)
        logger.info("STARTING MONITORING DEPLOYMENT")
        logger.info(f"Project: {self.project_id}")
        logger.info("=" * 60)
        
        # Define paths
        base_dir = Path(__file__).parent.parent
        channels_file = base_dir / 'policies' / 'notification_channels.yaml'
        policies_dir = base_dir / 'policies' / 'policies'
        
        # Step 1: Deploy notification channels
        if channels_file.exists():
            self.deploy_notification_channels(channels_file)
        else:
            logger.warning(f"Notification channels file not found: {channels_file}")
        
        # Step 2: Deploy alert policies
        if policies_dir.exists():
            self.deploy_alert_policies(policies_dir)
        else:
            logger.warning(f"Policies directory not found: {policies_dir}")
        
        logger.info("=" * 60)
        logger.info("DEPLOYMENT COMPLETED SUCCESSFULLY")
        logger.info("=" * 60)


def get_webhook_url_from_secret(secret_path: str, project_id: str) -> str:
    """
    Retrieve webhook URL from Google Secret Manager.

    Args:
        secret_path: The secret path (e.g., 'projects/PROJECT/secrets/SECRET/versions/latest')
        project_id: The GCP project ID

    Returns:
        The secret value (webhook URL)
    """
    if not secretmanager:
        logger.error("google-cloud-secret-manager not installed")
        return None
    
    try:
        client = secretmanager.SecretManagerServiceClient()
        
        # Handle both full paths and simple secret names
        if not secret_path.startswith('projects/'):
            secret_path = f"projects/{project_id}/secrets/{secret_path}/versions/latest"
        
        response = client.access_secret_version(request={"name": secret_path})
        secret_value = response.payload.data.decode('UTF-8')
        logger.info(f"Retrieved webhook URL from Secret Manager: {secret_path}")
        return secret_value
        
    except Exception as e:
        logger.error(f"Error retrieving secret from Secret Manager: {e}")
        return None


def main():
    """Main entry point for the deployment script."""
    # Get required project ID
    project_id = os.environ.get('TARGET_PROJECT')
    if not project_id:
        logger.error("TARGET_PROJECT environment variable is required")
        sys.exit(1)
    
    # Get webhook URL from various sources
    webhook_url = None
    
    # Priority 1: Direct webhook URL
    webhook_url = os.environ.get('WEBHOOK_URL')
    
    # Priority 2: Webhook URL from Secret Manager
    if not webhook_url:
        webhook_secret = os.environ.get('WEBHOOK_SECRET')
        if webhook_secret:
            webhook_url = get_webhook_url_from_secret(webhook_secret, project_id)
    
    if webhook_url:
        logger.info("Webhook URL configured for notifications")
    else:
        logger.warning("No webhook URL configured - webhook notifications will not work")
    
    # Initialize and run deployment
    try:
        manager = DeploymentManager(project_id, webhook_url)
        manager.run()
    except Exception as e:
        logger.error(f"Deployment failed: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
