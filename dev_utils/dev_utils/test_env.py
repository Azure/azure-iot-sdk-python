# Copyright (c) Microsoft. All rights reserved.
# Licensed under the MIT license. See LICENSE file in the project root for
# full license information.
import os

# The hub takes only Microsoft Entra ID for its service APIs (see service_credential.py).
IOTHUB_HOSTNAME = os.environ["IOTHUB_E2E_IOTHUB_HOSTNAME"]
IOTHUB_NAME = IOTHUB_HOSTNAME.split(".")[0]

# Device telemetry and twin change events are routed to this Event Hub, read with Microsoft Entra ID.
EVENTHUB_FULLY_QUALIFIED_NAMESPACE = os.environ["IOTHUB_E2E_EVENTHUB_FULLY_QUALIFIED_NAMESPACE"]
EVENTHUB_NAME = os.environ["IOTHUB_E2E_EVENTHUB_NAME"]
EVENTHUB_CONSUMER_GROUP = os.getenv("IOTHUB_E2E_EVENTHUB_CONSUMER_GROUP") or "$default"

DEVICE_CONNECTION_STRING = os.environ.get("IOTHUB_DEVICE_CONNECTION_STRING")
