# -------------------------------------------------------------------------
# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License. See License.txt in the project root for
# license information.
# --------------------------------------------------------------------------

import logging
from azure.iot.device.common.pipeline.config import BasePipelineConfig

logger = logging.getLogger(__name__)

DEFAULT_MAX_PENDING_INBOUND_ITEMS = 100


class IoTHubPipelineConfig(BasePipelineConfig):
    """A class for storing all configurations/options for IoTHub clients in the Azure IoT Python Device Client Library."""

    def __init__(
        self,
        hostname,
        device_id,
        module_id=None,
        product_info="",
        ensure_desired_properties=True,
        max_pending_inbound_items=DEFAULT_MAX_PENDING_INBOUND_ITEMS,
        **kwargs,
    ):
        """Initializer for IoTHubPipelineConfig which passes all unrecognized keyword-args down to BasePipelineConfig
        to be evaluated. This stacked options setting is to allow for unique configuration options to exist between the
        multiple clients, while maintaining a base configuration class with shared config options.

        :param str hostname: The hostname of the IoTHub to connect to
        :param str device_id: The device identity being used with the IoTHub
        :param str module_id: The module identity being used with the IoTHub
        :param str product_info: A custom identification string for the type of device connecting to Azure IoT Hub.
        :param bool ensure_desired_properties: Indicates if twin_patches should ensure the most
            recent desired properties patch has been received upon re-connections
        :param int max_pending_inbound_items: Maximum number of received items waiting to be
            handled, per handler or receive API. Items received beyond it are dropped. None means no limit.
        """
        super().__init__(hostname=hostname, **kwargs)

        # IoTHub Connection Details
        self.device_id = device_id
        self.module_id = module_id

        # Product Info
        self.product_info = product_info

        # Stage Behavior
        self.ensure_desired_properties = ensure_desired_properties
        self.max_pending_inbound_items = self._sanitize_max_pending_inbound_items(
            max_pending_inbound_items
        )

        # Now, the parameters below are not exposed to the user via kwargs. They need to be set by manipulating the IoTHubPipelineConfig object.
        # They are not in the BasePipelineConfig because these do not apply to the provisioning client.
        self.blob_upload = False
        self.method_invoke = False

    @staticmethod
    def _sanitize_max_pending_inbound_items(max_pending_inbound_items):
        if max_pending_inbound_items is None:
            return None
        if isinstance(max_pending_inbound_items, bool) or not isinstance(
            max_pending_inbound_items, int
        ):
            raise TypeError("Invalid type for 'max_pending_inbound_items'. Must be an int or None.")
        if max_pending_inbound_items <= 0:
            raise ValueError("'max_pending_inbound_items' must be greater than 0")
        return max_pending_inbound_items
