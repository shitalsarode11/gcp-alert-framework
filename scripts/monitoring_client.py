#!/usr/bin/env python3
"""
Google Cloud Monitoring API Client

This module provides a wrapper around the Google Cloud Monitoring API
for managing notification channels and alert policies.
"""

import logging
from typing import Any, Dict, List, Optional

from google.auth import default
from googleapiclient import discovery
from googleapiclient.errors import HttpError

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MonitoringClient:
    """Client for interacting with Google Cloud Monitoring API."""

    def __init__(self, project_id: str):
        """
        Initialize the Monitoring Client.

        Args:
            project_id: The GCP project ID
        """
        self.project_id = project_id
        self.project_name = f"projects/{project_id}"
        
        # Use Application Default Credentials
        credentials, _ = default()
        self.monitoring = discovery.build(
            'monitoring', 'v3', credentials=credentials, cache_discovery=False
        )
        logger.info(f"Initialized MonitoringClient for project: {project_id}")

    # Notification Channels
    
    def list_notification_channels(self) -> List[Dict[str, Any]]:
        """
        List all notification channels in the project.

        Returns:
            List of notification channel resources
        """
        try:
            request = self.monitoring.projects().notificationChannels().list(
                name=self.project_name
            )
            channels = []
            
            while request is not None:
                response = request.execute()
                channels.extend(response.get('notificationChannels', []))
                request = self.monitoring.projects().notificationChannels().list_next(
                    previous_request=request, previous_response=response
                )
            
            logger.info(f"Found {len(channels)} notification channels")
            return channels
            
        except HttpError as e:
            logger.error(f"Error listing notification channels: {e}")
            raise

    def get_channel_by_display_name(self, display_name: str) -> Optional[Dict[str, Any]]:
        """
        Find a notification channel by its display name.

        Args:
            display_name: The display name to search for

        Returns:
            The notification channel resource if found, None otherwise
        """
        channels = self.list_notification_channels()
        for channel in channels:
            if channel.get('displayName') == display_name:
                logger.info(f"Found existing channel: {display_name}")
                return channel
        return None

    def create_notification_channel(self, channel_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a new notification channel.

        Args:
            channel_config: The notification channel configuration

        Returns:
            The created notification channel resource
        """
        try:
            request = self.monitoring.projects().notificationChannels().create(
                name=self.project_name, body=channel_config
            )
            channel = request.execute()
            logger.info(f"Created notification channel: {channel.get('displayName')}")
            return channel
            
        except HttpError as e:
            logger.error(f"Error creating notification channel: {e}")
            raise

    def update_notification_channel(
        self, channel_name: str, channel_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Update an existing notification channel.

        Args:
            channel_name: The full resource name of the channel
            channel_config: The updated channel configuration

        Returns:
            The updated notification channel resource
        """
        try:
            # Preserve the name field
            channel_config['name'] = channel_name
            
            request = self.monitoring.projects().notificationChannels().patch(
                name=channel_name, body=channel_config
            )
            channel = request.execute()
            logger.info(f"Updated notification channel: {channel.get('displayName')}")
            return channel
            
        except HttpError as e:
            logger.error(f"Error updating notification channel: {e}")
            raise

    def ensure_notification_channel(self, channel_config: Dict[str, Any]) -> str:
        """
        Ensure a notification channel exists (create or update).

        Args:
            channel_config: The notification channel configuration

        Returns:
            The full resource name of the channel
        """
        display_name = channel_config.get('displayName')
        existing_channel = self.get_channel_by_display_name(display_name)
        
        if existing_channel:
            # Update existing channel
            channel = self.update_notification_channel(
                existing_channel['name'], channel_config
            )
        else:
            # Create new channel
            channel = self.create_notification_channel(channel_config)
        
        return channel['name']

    # Alert Policies
    
    def list_alert_policies(self) -> List[Dict[str, Any]]:
        """
        List all alert policies in the project.

        Returns:
            List of alert policy resources
        """
        try:
            request = self.monitoring.projects().alertPolicies().list(
                name=self.project_name
            )
            policies = []
            
            while request is not None:
                response = request.execute()
                policies.extend(response.get('alertPolicies', []))
                request = self.monitoring.projects().alertPolicies().list_next(
                    previous_request=request, previous_response=response
                )
            
            logger.info(f"Found {len(policies)} alert policies")
            return policies
            
        except HttpError as e:
            logger.error(f"Error listing alert policies: {e}")
            raise

    def get_policy_by_display_name(self, display_name: str) -> Optional[Dict[str, Any]]:
        """
        Find an alert policy by its display name.

        Args:
            display_name: The display name to search for

        Returns:
            The alert policy resource if found, None otherwise
        """
        policies = self.list_alert_policies()
        for policy in policies:
            if policy.get('displayName') == display_name:
                logger.info(f"Found existing policy: {display_name}")
                return policy
        return None

    def create_alert_policy(self, policy_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a new alert policy.

        Args:
            policy_config: The alert policy configuration

        Returns:
            The created alert policy resource
        """
        try:
            request = self.monitoring.projects().alertPolicies().create(
                name=self.project_name, body=policy_config
            )
            policy = request.execute()
            logger.info(f"Created alert policy: {policy.get('displayName')}")
            return policy
            
        except HttpError as e:
            logger.error(f"Error creating alert policy: {e}")
            raise

    def update_alert_policy(
        self, policy_name: str, policy_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Update an existing alert policy.

        Args:
            policy_name: The full resource name of the policy
            policy_config: The updated policy configuration

        Returns:
            The updated alert policy resource
        """
        try:
            # Preserve the name field
            policy_config['name'] = policy_name
            
            request = self.monitoring.projects().alertPolicies().patch(
                name=policy_name, body=policy_config
            )
            policy = request.execute()
            logger.info(f"Updated alert policy: {policy.get('displayName')}")
            return policy
            
        except HttpError as e:
            logger.error(f"Error updating alert policy: {e}")
            raise

    def ensure_alert_policy(self, policy_config: Dict[str, Any]) -> str:
        """
        Ensure an alert policy exists (create or update).

        Args:
            policy_config: The alert policy configuration

        Returns:
            The full resource name of the policy
        """
        display_name = policy_config.get('displayName')
        existing_policy = self.get_policy_by_display_name(display_name)
        
        if existing_policy:
            # Update existing policy
            policy = self.update_alert_policy(existing_policy['name'], policy_config)
        else:
            # Create new policy
            policy = self.create_alert_policy(policy_config)
        
        return policy['name']
