# Copyright (c) Microsoft. All rights reserved.
# Licensed under the MIT license. See LICENSE file in the project root for
# full license information.
import functools
import os
from azure.identity import AzurePipelinesCredential, DefaultAzureCredential


@functools.lru_cache(maxsize=None)
def get_service_credential():
    """Return the Microsoft Entra credential for the IoT Hub and Event Hubs service APIs.

    In an Azure Pipelines AzureCLI@2 task, this is the task's service connection (workload identity
    federation), which keeps issuing tokens for as long as the job runs; SYSTEM_ACCESSTOKEN must be
    set. Elsewhere, DefaultAzureCredential (e.g. after 'az login'). One instance is shared, so its
    tokens are cached.
    """
    service_connection_id = os.getenv("AZURESUBSCRIPTION_SERVICE_CONNECTION_ID")
    if service_connection_id:
        return AzurePipelinesCredential(
            tenant_id=os.environ["AZURESUBSCRIPTION_TENANT_ID"],
            client_id=os.environ["AZURESUBSCRIPTION_CLIENT_ID"],
            service_connection_id=service_connection_id,
            system_access_token=os.environ["SYSTEM_ACCESSTOKEN"],
        )
    return DefaultAzureCredential()
