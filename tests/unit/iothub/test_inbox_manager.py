# -------------------------------------------------------------------------
# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License. See License.txt in the project root for
# license information.
# --------------------------------------------------------------------------

import concurrent.futures
import pytest
import logging
from azure.iot.device.iothub.inbox_manager import InboxManager
from azure.iot.device import exceptions
from azure.iot.device.iothub.models import Message, MethodRequest
from azure.iot.device.iothub.aio.async_inbox import AsyncClientInbox
from azure.iot.device.iothub.sync_inbox import SyncClientInbox

logging.basicConfig(level=logging.DEBUG)


@pytest.fixture(
    params=[AsyncClientInbox, SyncClientInbox],
    ids=["Configured with AsyncClientInboxes", "Configured with SyncClientInboxes"],
)
def inbox_type(request):
    return request.param


@pytest.fixture
def manager(inbox_type):
    return InboxManager(inbox_type=inbox_type)


@pytest.fixture
def manager_unified_mode(inbox_type):
    m = InboxManager(inbox_type=inbox_type)
    m.use_unified_msg_mode = True
    return m


@pytest.fixture
def method_request():
    return MethodRequest(request_id="1", name="some_method", payload="{'key': 'value'}")


@pytest.mark.describe("InboxManager")
class TestInboxManager(object):
    @pytest.mark.it("Instantiates with 'Unified Message Mode' turned off")
    def test_Unified_mode(self, manager):
        assert manager.use_unified_msg_mode is False

    @pytest.mark.it("Instantiates with an empty unified message inbox")
    def test_instantiates_with_empty_unified_msg_inbox(self, manager):
        assert manager.unified_message_inbox.empty()

    @pytest.mark.it("Instantiates with an empty generic method request inbox")
    def test_instantiates_with_empty_generic_method_inbox(self, manager):
        assert manager.generic_method_request_inbox.empty()

    @pytest.mark.it("Instantiates with an empty twin patch inbox")
    def test_instantiates_with_empty_twin_patch_inbox(self, manager):
        assert manager.twin_patch_inbox.empty()

    @pytest.mark.it("Instantiates with an empty client event inbox")
    def test_instantiates_with_empty_client_event_inbox(self, manager):
        assert manager.client_event_inbox.empty()

    @pytest.mark.it("Instantiates with an empty C2D inbox")
    def test_instantiates_with_empty_c2d_inbox(self, manager):
        assert manager.c2d_message_inbox.empty()

    @pytest.mark.it("Instantiates with no input message inboxes")
    def test_instantiates_with_no_input_inboxes(self, manager):
        assert manager.input_message_inboxes == {}

    @pytest.mark.it("Instantiates with no specific method request inboxes")
    def test_instantiates_with_no_specific_method_inboxes(self, manager):
        assert manager.named_method_request_inboxes == {}


@pytest.mark.describe("InboxManager - .get_c2d_message_inbox()")
class TestInboxManagerGetC2DMessageInbox(object):
    @pytest.mark.it("Returns an inbox")
    def test_returns_inbox(self, manager, inbox_type):
        c2d_inbox = manager.get_c2d_message_inbox()
        assert isinstance(c2d_inbox, inbox_type)

    @pytest.mark.it("Returns the same inbox when called multiple times")
    def test_called_multiple_times_returns_same_inbox(self, manager):
        c2d_inbox_ref1 = manager.get_c2d_message_inbox()
        c2d_inbox_ref2 = manager.get_c2d_message_inbox()
        assert c2d_inbox_ref1 is c2d_inbox_ref2


@pytest.mark.describe("InboxManager - .get_unified_message_inbox()")
class TestInboxManagerGetUnifiedMessageInbox(object):
    @pytest.mark.it("Returns an inbox")
    def test_returns_inbox(self, manager, inbox_type):
        um_inbox = manager.get_unified_message_inbox()
        assert isinstance(um_inbox, inbox_type)

    @pytest.mark.it("Returns the same inbox when called multiple times")
    def test_called_multiple_times_returns_same_inbox(self, manager):
        um_inbox_ref1 = manager.get_unified_message_inbox()
        um_inbox_ref2 = manager.get_unified_message_inbox()
        assert um_inbox_ref1 is um_inbox_ref2


@pytest.mark.describe("InboxManager - .get_input_message_inbox()")
class TestInboxManagerGetInputMessageInbox(object):
    @pytest.mark.it("Returns an inbox")
    def test_get_input_message_inbox_returns_inbox(self, manager, inbox_type):
        input_name = "some_input"
        input_inbox = manager.get_input_message_inbox(input_name)
        assert isinstance(input_inbox, inbox_type)

    @pytest.mark.it("Returns the same inbox when called multiple times with the same input name")
    def test_get_input_message_inbox_called_multiple_times_with_same_input_name_returns_same_inbox(
        self, manager
    ):
        input_name = "some_input"
        input_inbox_ref1 = manager.get_input_message_inbox(input_name)
        input_inbox_ref2 = manager.get_input_message_inbox(input_name)
        assert input_inbox_ref1 is input_inbox_ref2

    @pytest.mark.it(
        "Returns a different inbox when called multiple times with a different input name"
    )
    def test_get_input_message_inbox_called_multiple_times_with_different_input_name_returns_different_inbox(
        self, manager
    ):
        input_inbox1 = manager.get_input_message_inbox("some_input")
        input_inbox2 = manager.get_input_message_inbox("some_other_input")
        assert input_inbox1 is not input_inbox2

    @pytest.mark.it(
        "Implicitly creates an input message inbox, that persists, when a new input name is provided"
    )
    def test_input_message_inboxes_persist_in_manager_after_creation(self, manager):
        assert manager.input_message_inboxes == {}  # empty dict - no inboxes
        input1 = "some_input"
        input_inbox1 = manager.get_input_message_inbox(input1)
        assert input1 in manager.input_message_inboxes.keys()
        assert input_inbox1 in manager.input_message_inboxes.values()


@pytest.mark.describe("InboxManager - .get_method_request_inbox()")
class TestInboxManagerGetMethodRequestInbox(object):
    @pytest.mark.it("Returns an inbox")
    @pytest.mark.parametrize(
        "method_name",
        [
            pytest.param("some_method", id="Called with a method name"),
            pytest.param(None, id="Called with no method name"),
        ],
    )
    def test_get_method_request_inbox_returns_inbox(self, manager, method_name, inbox_type):
        method_request_inbox = manager.get_method_request_inbox(method_name)
        assert isinstance(method_request_inbox, inbox_type)

    @pytest.mark.it("Returns the same inbox when called multiple times with the same method name")
    @pytest.mark.parametrize(
        "method_name",
        [
            pytest.param("some_method", id="Called with a method name"),
            pytest.param(None, id="Called with no method name"),
        ],
    )
    def test_get_method_request_inbox_called_multiple_times_with_same_method_name_returns_same_inbox(
        self, manager, method_name
    ):
        message_request_inbox1 = manager.get_method_request_inbox(method_name)
        message_request_inbox2 = manager.get_method_request_inbox(method_name)
        assert message_request_inbox1 is message_request_inbox2

    @pytest.mark.it(
        "Returns a different inbox when called multiple times with a different method name"
    )
    def test_get_method_request_inbox_called_multiple_times_with_different_method_name_returns_different_inbox(
        self, manager
    ):
        message_request_inbox1 = manager.get_method_request_inbox("some_method")
        message_request_inbox2 = manager.get_method_request_inbox("some_other_method")
        message_request_inbox3 = manager.get_method_request_inbox()
        assert message_request_inbox1 is not message_request_inbox2
        assert message_request_inbox1 is not message_request_inbox3
        assert message_request_inbox2 is not message_request_inbox3

    @pytest.mark.it(
        "Implicitly creates an method request inbox, that persists, when a new method name is provided"
    )
    def test_input_message_inboxes_persist_in_manager_after_creation(self, manager):
        assert manager.named_method_request_inboxes == {}  # empty dict - no inboxes
        method_name = "some_method"
        method_inbox = manager.get_method_request_inbox(method_name)
        assert method_name in manager.named_method_request_inboxes.keys()
        assert method_inbox in manager.named_method_request_inboxes.values()


@pytest.mark.describe("InboxManager - .get_twin_patch_inbox()")
class TestInboxManagerGetTwinPatchInbox(object):
    @pytest.mark.it("Returns an inbox")
    def test_returns_inbox(self, manager, inbox_type):
        tp_inbox = manager.get_twin_patch_inbox()
        assert isinstance(tp_inbox, inbox_type)

    @pytest.mark.it("Returns the same inbox when called multiple times")
    def test_called_multiple_times_returns_same_inbox(self, manager):
        tp_inbox_ref1 = manager.get_twin_patch_inbox()
        tp_inbox_ref2 = manager.get_twin_patch_inbox()
        assert tp_inbox_ref1 is tp_inbox_ref2


@pytest.mark.describe("InboxManager - .get_client_event_inbox()")
class TestInboxManagerGetClientEventInbox(object):
    @pytest.mark.it("Returns an inbox")
    def test_returns_inbox(self, manager, inbox_type):
        ce_inbox = manager.get_client_event_inbox()
        assert isinstance(ce_inbox, inbox_type)

    @pytest.mark.it("Returns the same inbox when called multiple times")
    def test_called_multiple_times_returns_same_inbox(self, manager):
        ce_inbox_ref1 = manager.get_client_event_inbox()
        ce_inbox_ref2 = manager.get_client_event_inbox()
        assert ce_inbox_ref1 is ce_inbox_ref2


@pytest.mark.describe("InboxManager - .clear_all_method_requests()")
class TestInboxManagerClearAllMethodRequests(object):
    @pytest.mark.it("Clears the generic method request inbox")
    def test_clears_generic_method_request_inbox(self, manager):
        generic_method_request_inbox = manager.get_method_request_inbox()
        assert generic_method_request_inbox.empty()
        manager.route_method_request(MethodRequest("id", "unrecognized_method_name", "payload"))
        assert not generic_method_request_inbox.empty()

        manager.clear_all_method_requests()
        assert generic_method_request_inbox.empty()

    @pytest.mark.it("Clears all specific method request inboxes")
    def test_clear_all_method_requests_clears_named_method_request_inboxes(self, manager):
        method_request_inbox1 = manager.get_method_request_inbox("some_method")
        method_request_inbox2 = manager.get_method_request_inbox("some_other_method")
        assert method_request_inbox1.empty()
        assert method_request_inbox2.empty()
        manager.route_method_request(MethodRequest("id1", "some_method", "payload"))
        manager.route_method_request(MethodRequest("id2", "some_other_method", "payload"))
        assert not method_request_inbox1.empty()
        assert not method_request_inbox2.empty()

        manager.clear_all_method_requests()
        assert method_request_inbox1.empty()
        assert method_request_inbox2.empty()


@pytest.mark.describe("InboxManager - .route_c2d_message() -- Standard Mode")
class TestInboxManagerRouteC2DMessage(object):
    @pytest.mark.it("Adds Message to the C2D message inbox")
    def test_adds_message_to_c2d_message_inbox(self, manager, message):
        c2d_inbox = manager.get_c2d_message_inbox()
        assert c2d_inbox.empty()
        delivered = manager.route_c2d_message(message)
        assert delivered
        assert not c2d_inbox.empty()
        assert message in c2d_inbox

    @pytest.mark.it("Does NOT add Message to the unified message inbox")
    def test_DOES_NOT_add_message_to_unified_inbox(self, manager, message):
        um_inbox = manager.get_unified_message_inbox()
        assert um_inbox.empty()
        delivered = manager.route_c2d_message(message)
        assert delivered
        assert um_inbox.empty()


@pytest.mark.describe("InboxManager - .route_c2d_message() -- Unified Message Mode")
class TestInboxManagerRouteC2DMessageUnified(object):
    @pytest.mark.it("Adds Message to the unified message inbox")
    def test_adds_message_to_unified_message_inbox(self, manager_unified_mode, message):
        manager = manager_unified_mode
        um_inbox = manager.get_unified_message_inbox()
        assert um_inbox.empty()
        delivered = manager.route_c2d_message(message)
        assert delivered
        assert not um_inbox.empty()
        assert message in um_inbox

    @pytest.mark.it("Does NOT add Message to the C2D message inbox")
    def test_DOES_NOT_add_message_to_c2d_inbox(self, manager_unified_mode, message):
        manager = manager_unified_mode
        c2d_inbox = manager.get_c2d_message_inbox()
        assert c2d_inbox.empty()
        delivered = manager.route_c2d_message(message)
        assert delivered
        assert c2d_inbox.empty()


@pytest.mark.describe("InboxManager - .route_input_message() -- Standard Mode")
class TestInboxManagerRouteInputMessage(object):
    @pytest.mark.it(
        "Adds Message to the input message inbox that corresponds to the input name, if it exists"
    )
    def test_adds_message_to_input_message_inbox(self, manager, message):
        input_name = "some_input"
        message.input_name = input_name
        input_inbox = manager.get_input_message_inbox(input_name)
        assert input_inbox.empty()
        delivered = manager.route_input_message(message)
        assert delivered
        assert not input_inbox.empty()
        assert message in input_inbox

    @pytest.mark.it(
        "Drops a Message if the input name does not correspond to an input message inbox"
    )
    def test_drops_message_to_unknown_input(self, manager, message):
        message.input_name = "not_a_real_input"
        delivered = manager.route_input_message(message)
        assert not delivered

    @pytest.mark.it("Does NOT add Message to the unified message inbox")
    def test_DOES_NOT_add_message_to_unified_inbox(self, manager, message):
        message.input_name = "some_input"
        manager.get_input_message_inbox(
            message.input_name
        )  # create a input inbox to be delivered to
        um_inbox = manager.get_unified_message_inbox()
        assert um_inbox.empty()
        delivered = manager.route_input_message(message)
        assert delivered
        assert um_inbox.empty()


@pytest.mark.describe("InboxManager - .route_input_message() -- Unified Message Mode")
class TestInboxManagerRouteInputMessageUnified(object):
    @pytest.mark.it("Adds Message to the unified message inbox")
    def test_adds_message_to_unified_message_inbox(self, manager_unified_mode, message):
        manager = manager_unified_mode
        message.input_name = "some_input"
        um_inbox = manager.get_unified_message_inbox()
        assert um_inbox.empty()
        delivered = manager.route_input_message(message)
        assert delivered
        assert not um_inbox.empty()
        assert message in um_inbox

    @pytest.mark.it("Does NOT add Message to a specific input message inbox, even if one exists")
    def test_DOES_NOT_add_message_to_input_inbox(self, manager_unified_mode, message):
        manager = manager_unified_mode
        input_name = "some_input"
        message.input_name = input_name
        input_inbox = manager.get_input_message_inbox(input_name)
        assert input_inbox.empty()
        delivered = manager.route_input_message(message)
        assert delivered
        assert input_inbox.empty()


@pytest.mark.describe("InboxManager - .route_method_request()")
class TestInboxManagerRouteMethodRequest(object):
    @pytest.mark.it(
        "Adds MethodRequest to the method request inbox corresponding to the method name, if it exists"
    )
    def test_calling_with_known_method_adds_method_to_named_method_inbox(
        self, manager, method_request
    ):
        # Establish an inbox with the corresponding method name
        named_method_inbox = manager.get_method_request_inbox(method_request.name)
        generic_method_inbox = manager.get_method_request_inbox()
        assert named_method_inbox.empty()
        assert generic_method_inbox.empty()

        delivered = manager.route_method_request(method_request)
        assert delivered

        # Method Request was delivered to the method inbox with the corresponding name
        assert not named_method_inbox.empty()
        assert method_request in named_method_inbox

        # Method Request was NOT delivered to the generic method inbox
        assert generic_method_inbox.empty()

    @pytest.mark.it(
        "Adds MethodRequest to the generic method request inbox, if no inbox corresponding to the method name exists"
    )
    def test_calling_with_unknown_method_adds_method_to_generic_method_inbox(
        self, manager, method_request
    ):
        # Do NOT get a specific named inbox - just the generic one
        generic_method_inbox = manager.get_method_request_inbox()
        assert generic_method_inbox.empty()

        delivered = manager.route_method_request(method_request)
        assert delivered

        # Method Request was delivered to the generic method inbox since method name was unknown
        assert not generic_method_inbox.empty()
        assert method_request in generic_method_inbox

    @pytest.mark.it(
        "Stops adding MethodRequests to the generic method request inbox once an inbox that corresponds to the method name exists"
    )
    def test_routes_method_to_generic_method_inbox_until_named_method_inbox_is_created(
        self, manager
    ):
        # Two MethodRequests for the SAME method name
        method_name = "some_method"
        method_request1 = MethodRequest(
            request_id="1", name=method_name, payload="{'key': 'value'}"
        )
        method_request2 = MethodRequest(
            request_id="2", name=method_name, payload="{'key': 'value'}"
        )

        # Do NOT get a specific named inbox - just the generic one
        generic_method_inbox = manager.get_method_request_inbox()
        assert generic_method_inbox.empty()

        # Route the first method request
        delivered_request1 = manager.route_method_request(method_request1)
        assert delivered_request1

        # Method Request 1 was delivered to the generic method inbox since the method name was unknown
        assert method_request1 in generic_method_inbox

        # Get an inbox for the specific method name
        named_method_inbox = manager.get_method_request_inbox(method_name)
        assert named_method_inbox.empty()

        # Route the second method request
        delivered_request2 = manager.route_method_request(method_request2)
        assert delivered_request2

        # Method Request 2 was delivered to its corresponding named inbox since the method name is known
        assert method_request2 in named_method_inbox
        assert method_request2 not in generic_method_inbox


def _route_input_message(manager, index):
    message = Message("message {}".format(index))
    message.input_name = "some_input"
    manager.get_input_message_inbox("some_input")
    return manager.route_input_message(message), manager.get_input_message_inbox("some_input")


def _route_c2d_message(manager, index):
    message = Message("message {}".format(index))
    return manager.route_c2d_message(message), manager.get_c2d_message_inbox()


def _route_unified_message(manager, index):
    manager.use_unified_msg_mode = True
    message = Message("message {}".format(index))
    return manager.route_c2d_message(message), manager.get_unified_message_inbox()


def _route_method_request(manager, index):
    request = MethodRequest(request_id=str(index), name="some_method", payload=None)
    return manager.route_method_request(request), manager.get_method_request_inbox()


def _route_twin_patch(manager, index):
    return manager.route_twin_patch({"index": index}), manager.get_twin_patch_inbox()


@pytest.mark.describe("InboxManager - routing with a 'max_pending_inbound_items' limit")
@pytest.mark.parametrize(
    "route_item",
    [
        _route_input_message,
        _route_c2d_message,
        _route_unified_message,
        _route_method_request,
        _route_twin_patch,
    ],
    ids=["Input message", "C2D message", "Unified message", "Method request", "Twin patch"],
)
class TestInboxManagerRouteWithLimit(object):
    @pytest.fixture
    def on_inbox_overflow(self, mocker):
        return mocker.MagicMock()

    @pytest.fixture
    def bounded_manager(self, inbox_type, on_inbox_overflow):
        return InboxManager(
            inbox_type=inbox_type, max_pending_inbound_items=2, on_inbox_overflow=on_inbox_overflow
        )

    @pytest.mark.it(
        "Drops the received item and reports a ClientError via 'on_inbox_overflow' when the inbox holds 'max_pending_inbound_items' items"
    )
    def test_drops_when_full(self, bounded_manager, on_inbox_overflow, route_item):
        assert route_item(bounded_manager, 0)[0] is True
        assert route_item(bounded_manager, 1)[0] is True
        assert on_inbox_overflow.call_count == 0

        routed, inbox = route_item(bounded_manager, 2)

        assert routed is False
        assert inbox.qsize() == 2
        assert on_inbox_overflow.call_count == 1
        assert isinstance(on_inbox_overflow.call_args[0][0], exceptions.ClientError)

    @pytest.mark.it("Reports only the first item dropped while the inbox stays full")
    def test_reports_once_per_overflow(self, bounded_manager, on_inbox_overflow, route_item):
        for index in range(10):
            route_item(bounded_manager, index)

        assert on_inbox_overflow.call_count == 1

    @pytest.mark.it("Accepts items again once the inbox has room, and reports the next overflow")
    def test_accepts_after_room(self, bounded_manager, on_inbox_overflow, route_item):
        for index in range(3):
            _, inbox = route_item(bounded_manager, index)
        inbox.clear()

        assert route_item(bounded_manager, 3)[0] is True
        route_item(bounded_manager, 4)
        assert route_item(bounded_manager, 5)[0] is False
        assert on_inbox_overflow.call_count == 2

    @pytest.mark.it(
        "Reports the next overflow once the inbox accepted an item, even if nearly full"
    )
    def test_reports_again_after_one_accepted(self, inbox_type, on_inbox_overflow, route_item):
        manager = InboxManager(
            inbox_type=inbox_type, max_pending_inbound_items=4, on_inbox_overflow=on_inbox_overflow
        )
        for index in range(5):
            _, inbox = route_item(manager, index)
        inbox.clear()
        for _ in range(3):
            manager.track_handler_invocation(inbox, concurrent.futures.Future())

        assert route_item(manager, 5)[0] is True
        assert route_item(manager, 6)[0] is False

        assert on_inbox_overflow.call_count == 2

    @pytest.mark.it("Counts running handler invocations for the inbox as pending items")
    def test_counts_handler_invocations(self, bounded_manager, route_item):
        _, inbox = route_item(bounded_manager, 0)
        inbox.clear()
        invocation = concurrent.futures.Future()
        bounded_manager.track_handler_invocation(inbox, invocation)
        assert route_item(bounded_manager, 1)[0] is True
        assert route_item(bounded_manager, 2)[0] is False

        invocation.set_result(None)

        assert bounded_manager.count_pending_items(inbox) == 1
        assert route_item(bounded_manager, 3)[0] is True

    @pytest.mark.it("Tracks a handler invocation that already completed")
    def test_tracks_completed_handler_invocation(self, bounded_manager, route_item):
        _, inbox = route_item(bounded_manager, 0)
        invocation = concurrent.futures.Future()
        invocation.set_result(None)

        bounded_manager.track_handler_invocation(inbox, invocation)

        assert bounded_manager.count_pending_items(inbox) == 1

    @pytest.mark.it(
        "Logs a warning naming the item and the number of items dropped since the inbox became full, for each dropped item"
    )
    def test_logs_each_drop(self, bounded_manager, route_item, caplog):
        for index in range(2):
            route_item(bounded_manager, index)
        caplog.clear()

        for index in range(2, 5):
            route_item(bounded_manager, index)

        drop_records = [r for r in caplog.records if r.levelno == logging.WARNING]
        assert len(drop_records) == 3
        for dropped_count, record in enumerate(drop_records, start=1):
            message = record.getMessage()
            assert message.startswith("Dropped received ")
            assert "({} dropped since it became full)".format(dropped_count) in message

    @pytest.mark.it("Does not limit the inbox when 'max_pending_inbound_items' is None")
    def test_no_limit(self, inbox_type, route_item):
        manager = InboxManager(inbox_type=inbox_type, max_pending_inbound_items=None)
        for index in range(50):
            routed, inbox = route_item(manager, index)
            assert routed is True
        assert inbox.qsize() == 50


@pytest.mark.describe("InboxManager - .route_background_exception()")
class TestInboxManagerRouteBackgroundException(object):
    @pytest.fixture
    def on_inbox_overflow(self, mocker):
        return mocker.MagicMock()

    @pytest.fixture
    def bounded_manager(self, inbox_type, on_inbox_overflow):
        return InboxManager(
            inbox_type=inbox_type, max_pending_inbound_items=2, on_inbox_overflow=on_inbox_overflow
        )

    @pytest.mark.it("Adds the event to the client event inbox")
    def test_adds_event(self, mocker, bounded_manager):
        event = mocker.MagicMock()

        assert bounded_manager.route_background_exception(event) is True

        assert event in bounded_manager.get_client_event_inbox()

    @pytest.mark.it(
        "Drops the event without reporting an overflow when the client event inbox has 'max_pending_inbound_items' pending items"
    )
    def test_drops_when_full(self, mocker, bounded_manager, on_inbox_overflow):
        event_inbox = bounded_manager.get_client_event_inbox()
        bounded_manager.route_background_exception(mocker.MagicMock())
        bounded_manager.track_handler_invocation(event_inbox, concurrent.futures.Future())
        event = mocker.MagicMock()

        assert bounded_manager.route_background_exception(event) is False

        assert event not in event_inbox
        assert on_inbox_overflow.call_count == 0

    @pytest.mark.it(
        "Does not limit the client event inbox when 'max_pending_inbound_items' is None"
    )
    def test_no_limit(self, mocker, inbox_type):
        manager = InboxManager(inbox_type=inbox_type, max_pending_inbound_items=None)
        for _ in range(50):
            assert manager.route_background_exception(mocker.MagicMock()) is True
