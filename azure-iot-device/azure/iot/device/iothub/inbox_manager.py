# -------------------------------------------------------------------------
# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License. See License.txt in the project root for
# license information.
# --------------------------------------------------------------------------
"""This module contains a manager for inboxes."""

import logging
import threading
from azure.iot.device import exceptions

logger = logging.getLogger(__name__)


class InboxManager(object):
    """Manages the various Inboxes for a client.

    :ivar c2d_message_inbox: The C2D message Inbox.
    :ivar input_message_inboxes: A dictionary mapping input names to input message Inboxes.
    :ivar generic_method_request_inbox: The generic method request Inbox.
    :ivar named_method_request_inboxes: A dictionary mapping method names to method request Inboxes.
    """

    def __init__(self, inbox_type, max_pending_inbound_items=None, on_inbox_overflow=None):
        """Initializer for the InboxManager.

        :param inbox_type: An Inbox class that the manager will use to create Inboxes.
        :param int max_pending_inbound_items: Maximum number of pending items per Inbox, counting
            both the items in the Inbox and the handler invocations still running for it. Received
            items and background exception events arriving at the limit are dropped. None means no
            limit.
        :param on_inbox_overflow: Optional function called with an Exception when an Inbox
            starts dropping received items.
        """
        self._create_inbox = inbox_type
        self.max_pending_inbound_items = max_pending_inbound_items
        self._on_inbox_overflow = on_inbox_overflow
        # Number of received items each Inbox dropped since it last accepted one
        self._dropped_item_counts = {}
        # Number of running handler invocations for items taken from each Inbox
        self._handler_invocation_counts = {}
        self._handler_invocation_counts_lock = threading.Lock()
        self.unified_message_inbox = self._create_inbox()
        self.generic_method_request_inbox = self._create_inbox()
        self.twin_patch_inbox = self._create_inbox()
        self.client_event_inbox = self._create_inbox()

        # These inboxes are used only for non-unified receives, using APIs which are now
        # deprecated on the client. However we need to keep them functional for backwards
        # compatibility
        self.c2d_message_inbox = self._create_inbox()
        self.input_message_inboxes = {}
        self.named_method_request_inboxes = {}

        # Set this value to True if want to only use unified message mode
        self.use_unified_msg_mode = False

    def get_unified_message_inbox(self):
        """Retrieve the Inbox for all messages (C2D and Input)"""
        return self.unified_message_inbox

    def get_input_message_inbox(self, input_name):
        """Retrieve the input message Inbox for a given input.

        If the Inbox does not already exist, it will be created.

        :param str input_name: The name of the input for which the associated Inbox is desired.
        :returns: An Inbox for input messages on the selected input.
        """
        try:
            inbox = self.input_message_inboxes[input_name]
        except KeyError:
            # Create new Inbox for input if it does not yet exist
            inbox = self._create_inbox()
            self.input_message_inboxes[input_name] = inbox

        return inbox

    def get_c2d_message_inbox(self):
        """Retrieve the Inbox for C2D messages.

        :returns: An Inbox for C2D messages.
        """
        return self.c2d_message_inbox

    def get_method_request_inbox(self, method_name=None):
        """Retrieve the method request Inbox for a given method name if provided,
        or for generic method requests if not.

        If the Inbox does not already exist, it will be created.

        :param str method_name: Optional. The name of the method for which the
        associated Inbox is desired.
        :returns: An Inbox for method requests.
        """
        if method_name:
            try:
                inbox = self.named_method_request_inboxes[method_name]
            except KeyError:
                # Create a new Inbox for the method name
                inbox = self._create_inbox()
                self.named_method_request_inboxes[method_name] = inbox
        else:
            inbox = self.generic_method_request_inbox

        return inbox

    def get_twin_patch_inbox(self):
        """Retrieve the Inbox for twin patches that arrive from the service

        :returns: An Inbox for twin patches
        """
        return self.twin_patch_inbox

    def get_client_event_inbox(self):
        """Retrieve the Inbox for events that occur within the client

        :returns: An Inbox for client events
        """
        return self.client_event_inbox

    def get_all_inboxes(self):
        """Retrieve every inbox managed by this instance."""
        return (
            self.unified_message_inbox,
            self.generic_method_request_inbox,
            self.twin_patch_inbox,
            self.client_event_inbox,
            self.c2d_message_inbox,
            *self.input_message_inboxes.values(),
            *self.named_method_request_inboxes.values(),
        )

    def clear_all_method_requests(self):
        """Delete all method requests currently in inboxes."""
        self.generic_method_request_inbox.clear()
        for inbox in self.named_method_request_inboxes.values():
            inbox.clear()

    def track_handler_invocation(self, inbox, future):
        """Count a handler invocation as a pending item of an Inbox until it completes.

        :param inbox: The Inbox the handled item was taken from.
        :param future: The Future of the handler invocation.
        """
        with self._handler_invocation_counts_lock:
            self._handler_invocation_counts[inbox] = (
                self._handler_invocation_counts.get(inbox, 0) + 1
            )

        def stop_tracking_handler_invocation(_):
            with self._handler_invocation_counts_lock:
                self._handler_invocation_counts[inbox] -= 1

        # Called right away (in this thread) if the invocation already completed, so this must
        # not hold the lock
        future.add_done_callback(stop_tracking_handler_invocation)

    def count_pending_items(self, inbox):
        """Count the items of an Inbox that are not handled yet.

        :param inbox: The Inbox.

        :returns: The number of items in the Inbox plus its running handler invocations.
        """
        with self._handler_invocation_counts_lock:
            handler_invocation_count = self._handler_invocation_counts.get(inbox, 0)
        return inbox.qsize() + handler_invocation_count

    def _is_full(self, inbox):
        """Check if an Inbox has max_pending_inbound_items pending items.

        :param inbox: The Inbox.

        :returns: Boolean indicating if the Inbox is full.
        """
        return (
            self.max_pending_inbound_items is not None
            and self.count_pending_items(inbox) >= self.max_pending_inbound_items
        )

    def _put_unless_full(self, inbox, item, item_description):
        """Put a received item into an Inbox, or drop it if the Inbox is full.

        Each dropped item is logged as a warning. The first item dropped since the Inbox last
        accepted an item is also reported to on_inbox_overflow.

        :param inbox: The Inbox to put the item in.
        :param item: The received item.
        :param str item_description: Description of the item for logs, e.g. "twin patch".

        :returns: Boolean indicating if the item was put in the Inbox.
        """
        if self._is_full(inbox):
            dropped_count = self._dropped_item_counts.get(inbox, 0) + 1
            self._dropped_item_counts[inbox] = dropped_count
            message = "Dropped received {}: its inbox has {} unhandled items ({} dropped since it became full)".format(
                item_description, self.max_pending_inbound_items, dropped_count
            )
            logger.warning(message)
            if dropped_count == 1 and self._on_inbox_overflow:
                self._on_inbox_overflow(exceptions.ClientError(message))
            return False

        if inbox in self._dropped_item_counts:
            logger.warning(
                "Accepting received {} again after dropping {}".format(
                    item_description, self._dropped_item_counts.pop(inbox)
                )
            )
        inbox.put(item)
        return True

    def route_background_exception(self, event):
        """Put a background exception ClientEvent into the client event Inbox, unless it is full.

        :param event: The background exception ClientEvent.

        :returns: Boolean indicating if the event was put in the client event Inbox.
        """
        if self._is_full(self.client_event_inbox):
            logger.debug("Client event inbox full - dropping background exception event")
            return False
        self.client_event_inbox.put(event)
        return True

    def route_input_message(self, incoming_message):
        """Route an incoming input message

        In unified message mode, route to the unified message inbox

        In standard mode, route to the corresponding input message Inbox. If the input
        is unknown, the message will be dropped.

        :param incoming_message: The message to be routed.

        :returns: Boolean indicating if message was successfully routed or not.
        """
        input_name = incoming_message.input_name
        if self.use_unified_msg_mode:
            # Put in the unified message inbox if in simplified mode
            return self._put_unless_full(
                self.unified_message_inbox, incoming_message, "input message"
            )
        else:
            # If not in simplified mode, get a specific inbox for the input
            try:
                inbox = self.input_message_inboxes[input_name]
            except KeyError:
                logger.warning(
                    "No input message inbox for {} - dropping message".format(input_name)
                )
                return False
            else:
                logger.debug("Routing input message to {} inbox".format(input_name))
                return self._put_unless_full(
                    inbox, incoming_message, "input message for {}".format(input_name)
                )

    def route_c2d_message(self, incoming_message):
        """Route an incoming C2D message

        In unified message mode, route to the unified message inbox.

        In standard mode, route to to the C2D message Inbox.

        :param incoming_message: The message to be routed.

        :returns: Boolean indicating if message was successfully routed or not.
        """
        if self.use_unified_msg_mode:
            # Put in the unified message inbox if in simplified mode
            return self._put_unless_full(
                self.unified_message_inbox, incoming_message, "C2D message"
            )
        else:
            logger.debug("Routing C2D message to inbox")
            return self._put_unless_full(self.c2d_message_inbox, incoming_message, "C2D message")

    def route_method_request(self, incoming_method_request):
        """Route an incoming method request to the correct method request Inbox.

        If the method name is recognized, it will be routed to a method-specific Inbox.
        Otherwise, it will be routed to the generic method request Inbox.

        :param incoming_method_request: The method request to be routed.

        :returns: Boolean indicating if the method request was successfully routed or not.
        """
        try:
            inbox = self.named_method_request_inboxes[incoming_method_request.name]
        except KeyError:
            inbox = self.generic_method_request_inbox
        return self._put_unless_full(
            inbox,
            incoming_method_request,
            "method request for {}".format(incoming_method_request.name),
        )

    def route_twin_patch(self, incoming_patch):
        """Route an incoming twin patch to the twin patch Inbox.

        :param incoming_patch: The patch to be routed.

        :returns: Boolean indicating if patch was successfully routed or not.
        """
        logger.debug("Routing twin patch to inbox")
        return self._put_unless_full(self.twin_patch_inbox, incoming_patch, "twin patch")
