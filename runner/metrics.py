from functools import partial
from itertools import product

from django_eventstream.views import get_listener_manager
from prometheus_client import Counter, Gauge

from .models import Config, Pattern, State

# Runner Events

RUNNER_LAST_STARTED = Gauge(
    "jelkob_runner_last_started_timestamp_seconds",
    "Timestamp of the last start event from the runner.",
    multiprocess_mode="mostrecent",
)

RUNNER_LAST_STOPPED = Gauge(
    "jelkob_runner_last_stopped_timestamp_seconds",
    "Timestamp of the last stop event from the runner.",
    multiprocess_mode="mostrecent",
)

RUNNER_LAST_PING = Gauge(
    "jelkob_runner_last_ping_timestamp_seconds",
    "Timestamp of the last ping from the runner.",
    multiprocess_mode="mostrecent",
)

RUNNER_EVENTS = Counter(
    "jelkob_runner_events_total",
    "Total number of events received from the runner.",
    ["event"],
)

RUNNER_ACTIVE = Gauge(
    "jelkob_runner_active",
    "Whether the runner is currently considered active.",
    multiprocess_mode="mostrecent",
)

RUNNER_ACTIVE.set_function(lambda: float(State.get_solo().runner_is_active))


# Runner Patterns

RUNNER_PATTERNS = Gauge(
    "jelkob_runner_patterns_available",
    "Number of patterns currently available.",
    ["enabled", "visible"],
)

RUNNER_DURATION = Gauge(
    "jelkob_runner_patterns_duration_total_seconds",
    "Total duration of all enabled patterns.",
)


def count_patterns(enabled, visible):
    return Pattern.objects.filter(enabled=enabled, visible=visible).count()


def count_duration():
    default = Config.get_solo().default_duration
    durations = Pattern.objects.filter(enabled=True).values_list("duration", flat=True)
    return sum(duration or default for duration in durations)


for enabled, visible in product((True, False), repeat=2):
    RUNNER_PATTERNS.labels(
        str(enabled).lower(),
        str(visible).lower(),
    ).set_function(partial(count_patterns, enabled, visible))

RUNNER_DURATION.set_function(count_duration)


# Event Streams

EVENT_STREAM_SUBSCRIPTIONS = Gauge(
    "jelkob_runner_event_stream_subscriptions",
    "Number of active event stream subscriptions per channel",
    ["channel"],
)


def count_subscribers(channel):
    manager = get_listener_manager()
    with manager.lock:
        return len(manager.listeners_by_channel.get(channel, ()))


for channel in ("control", "status"):
    EVENT_STREAM_SUBSCRIPTIONS.labels(channel).set_function(
        lambda channel=channel: count_subscribers(channel)
    )
