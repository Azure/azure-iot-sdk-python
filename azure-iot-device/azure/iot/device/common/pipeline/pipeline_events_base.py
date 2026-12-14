# --------------------------------------------------------------------------------------------
# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License. See License.txt in the project root for
# license information.
# --------------------------------------------------------------------------


class PipelineEvent(object):
    """
    A base class for data objects representing events that travels up the pipeline.

    PipelineEvent objects are used for anything that happens inside the pipeline that
    cannot be attributed to a specific operation, such as a spontaneous disconnect.

    PipelineEvents flow up the pipeline until they reach the client.  Every stage
    has the opportunity to handle a given event.  If they don't handle it, they
    should pass it up to the next stage (this is the default behavior).  Stages
    have the opportunity to tie a PipelineEvent to a PipelineOperation object
    if they are waiting for a response for that particular operation.

    :ivar name: The name of the event.  This is used primarily for logging
    :type name: str
    """

    def __init__(self):
        """
        Initializer for PipelineEvent objects.
        """
        if self.__class__ == PipelineEvent:
            raise TypeError(
                "Cannot instantiate PipelineEvent object.  You need to use a derived class"
            )
        self.name = self.__class__.__name__


class ResponseEvent(PipelineEvent):
    """
    A PipelineEvent object which is the second part of an RequestAndResponseOperation operation
    (the response).  The RequestAndResponseOperation represents the common operation of sending
    a request to iothub with a request_id ($rid) value and waiting for a response with
    the same $rid value.  This convention is used by both Twin and Provisioning features.

    The response represented by this event has not yet been matched to the corresponding
    RequestOperation operation.  That matching is done by the CoordinateRequestAndResponseStage
    stage which takes the contents of this event and puts it into the RequestAndResponseOperation
    operation with the matching $rid value.

    :ivar request_id: The request ID which will eventually be used to match a RequestOperation
      operation to this event.
    :type request_id: str
    :ivar status_code: The status code returned by the response.  Any value under 300 is
        considered success.
    :type status_code: int
    :ivar response_body: The body of the response.
    :type response_body: str
    :ivar retry_after: A retry interval value that was extracted from the topic.
    :type retry_after: int
    """

    def __init__(self, request_id, status_code, response_body, retry_after=None):
        super().__init__()
        self.request_id = request_id
        self.status_code = status_code
        self.response_body = response_body
        self.retry_after = retry_after


class ConnectedEvent(PipelineEvent):
    """
    A PipelineEvent object indicating a connection has been established.
    """

    pass


class DisconnectedEvent(PipelineEvent):
    """
    A PipelineEvent object indicating a connection has been dropped.

    Connection policy sets hard when an unexpected loss ends pending pipeline work instead of
    continuing recovery. Explicit disconnect and shutdown operations carry their own cleanup
    policy. This flag does not describe a protocol packet or reset protocol session state.
    """

    def __init__(self, hard=False):
        super().__init__()
        self.hard = hard


class NewSasTokenRequiredEvent(PipelineEvent):
    """
    A PipelineEvent object indicating that a new SasToken must be provided.
    """

    pass


class BackgroundExceptionEvent(PipelineEvent):
    """
    An exception was raised in a background thread
    """

    def __init__(self, e):
        super().__init__()
        self.e = e
