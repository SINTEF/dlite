"""Test timeouts of the http storage plugin and DLITE_OFFLINE.

Uses a non-routable address, so no network access is needed.  Depending
on the network configuration, connecting to it either hangs until the
timeout or fails immediately.  The tests therefore only check upper
bounds on the time spent.
"""
import os
import time

import dlite
from dlite.testutils import importskip, raises

importskip("requests")  # skip this test if requests is not available


# Non-routable address (RFC 1918), which should never answer
url = "http://10.255.255.1/meta/0.1/NoSuchEntity"

# Load the storage plugins before measuring any time.  Otherwise the
# first call would include loading all Python storage plugins, which may
# take a few seconds on a busy CI runner.
dlite.Storage.load_plugins()


def elapsed(func, *args, **kwargs):
    """Calls `func`, which must fail, and returns the elapsed time."""
    t0 = time.monotonic()
    with raises(dlite.DLiteError):
        func(*args, **kwargs)
    return time.monotonic() - t0


# The timeout option bounds the time for an explicit load
t = elapsed(dlite.Instance.from_location, "http", url, options="timeout=1")
assert t < 2.5, f"explicit load with timeout=1 took {t:.1f} s"


# The automatic download of unknown metadata is bounded by the
# default timeout of 3 seconds
os.environ.pop("DLITE_OFFLINE", None)
t = elapsed(dlite.get_instance, url)
assert t < 5, f"automatic download took {t:.1f} s"


# In offline mode, the automatic download is not tried
os.environ["DLITE_OFFLINE"] = "yes"
t = elapsed(dlite.get_instance, url)
assert t < 1, f"lookup in offline mode took {t:.1f} s"

# ...but explicit loads with the http plugin still work
with raises(dlite.DLiteStorageOpenError):
    dlite.Instance.from_location("http", url, options="timeout=1")
