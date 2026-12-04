# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License. See License.txt in the project root for
# license information.
import pytest
from dev_utils import test_env, ServiceHelperSync
from dev_utils.service_credential import get_service_credential
import logging
import datetime
import const
from utils import create_client_object
from azure.iot.device.iothub import IoTHubDeviceClient, IoTHubModuleClient

logger = logging.getLogger(__name__)
logger.setLevel(level=logging.INFO)


@pytest.fixture(scope="function")
def brand_new_client(device_identity, client_kwargs, service_helper, device_id, module_id):
    service_helper.set_identity(device_id, module_id)

    # Keep this here.  It is useful to see this info inside the inside devops pipeline test failures.
    logger.info(
        "Connecting device_id={}, module_id={}, to hub={} at {} (UTC)".format(
            device_id,
            module_id,
            test_env.IOTHUB_HOSTNAME,
            datetime.datetime.now(datetime.timezone.utc),
        )
    )

    client = create_client_object(
        device_identity, client_kwargs, IoTHubDeviceClient, IoTHubModuleClient
    )

    yield client

    logger.info("---------------------------------------")
    logger.info("test is complete.  Shutting down client")
    logger.info("---------------------------------------")

    client.shutdown()

    logger.info("-------------------------------------------")
    logger.info("test is complete.  client shutdown complete")
    logger.info("-------------------------------------------")


@pytest.fixture(scope="function")
def client(brand_new_client):
    client = brand_new_client

    client.connect()

    yield client


@pytest.fixture(scope="session")
def service_helper():
    service_helper = ServiceHelperSync(
        iothub_hostname=test_env.IOTHUB_HOSTNAME,
        eventhub_fully_qualified_namespace=test_env.EVENTHUB_FULLY_QUALIFIED_NAMESPACE,
        eventhub_name=test_env.EVENTHUB_NAME,
        eventhub_consumer_group=test_env.EVENTHUB_CONSUMER_GROUP,
        credential=get_service_credential(),
    )
    try:
        service_helper.wait_until_ready(timeout=const.E2E_TIMEOUT)
        yield service_helper
    finally:
        logger.info("----------------------------")
        logger.info("shutting down service_helper")
        logger.info("----------------------------")

        service_helper.shutdown()

        logger.info("---------------------------------")
        logger.info("service helper shut down complete")
        logger.info("---------------------------------")
