# -------------------------------------------------------------------------
# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License. See License.txt in the project root for
# license information.
# --------------------------------------------------------------------------
import sys
import pytest
import logging
from azure.iot.device.common.pipeline import pipeline_events_base
from tests.unit.common.pipeline import pipeline_event_test

logging.basicConfig(level=logging.DEBUG)
this_module = sys.modules[__name__]


@pytest.mark.describe("PipelineEvent")
class TestPipelineOperation(object):
    @pytest.mark.it("Can't be instantiated")
    def test_instantiate(self):
        with pytest.raises(TypeError):
            pipeline_events_base.PipelineEvent()


pipeline_event_test.add_event_test(
    cls=pipeline_events_base.ResponseEvent,
    module=this_module,
    positional_arguments=["request_id", "status_code", "response_body"],
    keyword_arguments={},
)

pipeline_event_test.add_event_test(
    cls=pipeline_events_base.ConnectedEvent,
    module=this_module,
    positional_arguments=[],
    keyword_arguments={},
)

pipeline_event_test.add_event_test(
    cls=pipeline_events_base.DisconnectedEvent,
    module=this_module,
    positional_arguments=[],
    keyword_arguments={},
)


@pytest.mark.describe("DisconnectedEvent - Pipeline recovery policy")
class TestDisconnectedEventPolicy(object):
    @pytest.mark.it("Does not abandon work before connection policy classifies the loss")
    def test_default(self):
        assert pipeline_events_base.DisconnectedEvent().hard is False

    @pytest.mark.it("Can report a loss for which recovery will not continue")
    def test_hard(self):
        assert pipeline_events_base.DisconnectedEvent(hard=True).hard is True


pipeline_event_test.add_event_test(
    cls=pipeline_events_base.NewSasTokenRequiredEvent,
    module=this_module,
    positional_arguments=[],
    keyword_arguments={},
)

pipeline_event_test.add_event_test(
    cls=pipeline_events_base.BackgroundExceptionEvent,
    module=this_module,
    positional_arguments=["e"],
    keyword_arguments={},
)
