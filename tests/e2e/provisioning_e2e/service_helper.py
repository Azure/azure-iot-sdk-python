# -------------------------------------------------------------------------
# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License. See License.txt in the project root for
# license information.
# --------------------------------------------------------------------------

from azure.iot.hub import IoTHubRegistryManager
from azure.iot.hub.auth import AzureIdentityCredentialAdapter
from msrest.exceptions import HttpOperationError
from provisioningserviceclient import ProvisioningServiceClient
from provisioningserviceclient.protocol import (
    ProvisioningServiceClient as GeneratedProvisioningServiceClient,
)
from dev_utils.service_credential import get_service_credential
import time
import random

max_failure_count = 5

initial_backoff = 10

DPS_SERVICE_TOKEN_SCOPE = "https://azure-devices-provisioning.net/.default"
# provisioningserviceclient sends 2018-09-01-preview by default. This is the version the Azure CLI
# uses for the DPS service API with Microsoft Entra ID ('az iot dps ... --auth-type login').
DPS_SERVICE_API_VERSION = "2026-11-01"


def run_with_retry(fun, args, kwargs):
    failures_left = max_failure_count
    retry = True
    backoff = initial_backoff + random.randint(1, 10)

    while retry:
        try:
            return fun(*args, **kwargs)
        except HttpOperationError as e:
            resp = e.response.json()
            retry = False
            if "Message" in resp:
                if resp["Message"].startswith("ErrorCode:ThrottlingBacklogTimeout"):
                    retry = True
            if retry and failures_left:
                failures_left = failures_left - 1
                print("{} failures left before giving up".format(failures_left))
                print("sleeping for {} seconds".format(backoff))
                time.sleep(backoff)
                backoff = backoff * 2
            else:
                raise e


class EntraProvisioningServiceClient(ProvisioningServiceClient):
    """ProvisioningServiceClient that authenticates to the DPS service API with Microsoft Entra ID
    instead of a DPS shared access key."""

    def __init__(self, host_name):
        self.host_name = host_name
        self._runtime_client = GeneratedProvisioningServiceClient(
            AzureIdentityCredentialAdapter(get_service_credential(), DPS_SERVICE_TOKEN_SCOPE),
            "https://" + host_name,
        )
        self._runtime_client.api_version = DPS_SERVICE_API_VERSION
        # Same reason as in Helper: fail a hung request before the tests' own timeout.
        self._runtime_client.config.connection.timeout = 10


class Helper:
    """Reads and deletes the devices DPS registers, on the linked hub, with Microsoft Entra ID."""

    def __init__(self, iothub_hostname):
        self.registry_manager = IoTHubRegistryManager.from_token_credential(
            iothub_hostname, get_service_credential()
        )
        # msrest waits 100 seconds for an answer by default, past the tests' own timeouts. A read
        # that times out sooner is retried by msrest's retry policy.
        self.registry_manager.protocol.config.connection.timeout = 10

    def get_device(self, device_id):
        return run_with_retry(self.registry_manager.get_device, (device_id,), {})

    def try_delete_device(self, device_id):
        try:
            run_with_retry(self.registry_manager.delete_device, (device_id,), {})
            return True
        except HttpOperationError:
            return False
