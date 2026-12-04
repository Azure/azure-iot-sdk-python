# Copyright (c) Microsoft. All rights reserved.
# Licensed under the MIT license. See LICENSE file in the project root for
# full license information.
from .service_helper_sync import ServiceHelperSync
import asyncio
import concurrent.futures

# TODO: Consider removing injectable executors.


class ServiceHelper:
    def __init__(
        self,
        iothub_hostname,
        eventhub_fully_qualified_namespace,
        eventhub_name,
        eventhub_consumer_group,
        credential,
        executor=None,
    ):
        self._owns_executor = executor is None
        self._executor = executor or concurrent.futures.ThreadPoolExecutor()
        self._inner_object = ServiceHelperSync(
            iothub_hostname,
            eventhub_fully_qualified_namespace,
            eventhub_name,
            eventhub_consumer_group,
            credential,
        )

    async def _run_in_executor(self, func, *args):
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(self._executor, func, *args)

    def set_identity(self, device_id, module_id):
        return self._inner_object.set_identity(device_id, module_id)

    async def wait_until_ready(self, timeout):
        return await self._run_in_executor(self._inner_object.wait_until_ready, timeout)

    async def set_desired_properties(self, desired_props):
        return await self._run_in_executor(self._inner_object.set_desired_properties, desired_props)

    async def invoke_method(
        self,
        method_name,
        payload,
        connect_timeout_in_seconds=None,
        response_timeout_in_seconds=None,
    ):
        return await self._run_in_executor(
            self._inner_object.invoke_method,
            method_name,
            payload,
            connect_timeout_in_seconds,
            response_timeout_in_seconds,
        )

    async def send_c2d(
        self,
        payload,
        properties,
    ):
        return await self._run_in_executor(self._inner_object.send_c2d, payload, properties)

    async def wait_for_eventhub_arrival(self, message_id, timeout=60, event_filter=None):
        return await self._run_in_executor(
            self._inner_object.wait_for_eventhub_arrival,
            message_id,
            timeout,
            event_filter,
        )

    async def get_next_reported_patch_arrival(self, block=True, timeout=240):
        return await self._run_in_executor(
            self._inner_object.get_next_reported_patch_arrival,
            block,
            timeout,
        )

    async def shutdown(self):
        await self._run_in_executor(self._inner_object.shutdown)

        if self._owns_executor:
            self._executor.shutdown(wait=True)
        return
