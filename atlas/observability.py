import os

from functools import lru_cache
from contextlib import nullcontext


def is_tracing_enabled():

    return (
        os.getenv(
            "ATLAS_TRACING_ENABLED", "false"
        ).lower() == "true"
    )


@lru_cache(maxsize=1)
def get_langfuse_client():

    from langfuse import Langfuse

    return Langfuse()


def observe_operation(name, as_type="span", **kwargs):

    if not is_tracing_enabled():
        return nullcontext()

    client = get_langfuse_client()

    return client.start_as_current_observation(
        name=name,
        as_type=as_type,
        **kwargs
    )


def flush_traces():

    if is_tracing_enabled():
        get_langfuse_client().flush()