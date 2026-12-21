"""DLite storage plugin for fetching instances with HTTP GET requests.

This simple plugin was initially added to support the entity service (see
https://github.com/SINTEF/dlite-entities-service), but may have other uses.
"""
import os
import socket
import subprocess
import tempfile
import time
from urllib.parse import urlsplit

import requests

import dlite
from dlite.options import Options


def connect_timeout(url, deadline):
    """Returns the connect timeout to pass to `requests` for `url`, such
    that the total time spent on connecting is at most `deadline` seconds.

    The connect timeout of `requests` applies to each IP address that the
    host resolves to.  Unreachable hosts with many addresses may therefore
    take much longer than the timeout to fail.  This function divides the
    time remaining after resolving the host name evenly between the
    addresses.
    """
    t0 = time.monotonic()
    parts = urlsplit(url)
    port = parts.port or (443 if parts.scheme == "https" else 80)
    try:
        naddr = len(
            socket.getaddrinfo(parts.hostname, port, type=socket.SOCK_STREAM)
        )
    except (OSError, UnicodeError):
        naddr = 1  # let requests report the error
    remaining = deadline - (time.monotonic() - t0)
    return max(remaining, 0.1) / max(naddr, 1)


class http(dlite.DLiteStorageBase):
    """DLite storage plugin that fetches instances with HTTP GET."""

    def open(self, location, options=None):
        """Opens `location`.

        Arguments:
            location: web address to access
            options: Supported options:

                - `single`: Whether the input is assumed to be in single-
                  entity form.  The default (`"auto"`) will try to infer
                  it automatically.
                - `timeout`: Timeout in seconds.  It is the maximum
                  total time for connecting to the server, regardless of
                  how many IP addresses the host name resolves to, and
                  the maximum time to wait for the server to send data.
                  Default: 3.

        """
        self.options = Options(options, defaults="single=auto;timeout=3")
        timeout = float(self.options.timeout)

        try:
            r = requests.get(
                location,
                timeout=(connect_timeout(location, timeout), timeout),
            )
            if not r.ok:
                raise dlite.DLiteStorageOpenError(
                    f"HTTP GET {location} failed: {r.status_code} {r.reason}"
                )
            self.content = r.json()
        except requests.RequestException as exc:
            # Includes timeouts, connection errors and invalid JSON
            raise dlite.DLiteStorageOpenError(
                f"HTTP GET {location} failed: {exc}"
            ) from exc
        if "detail" in self.content:
            raise dlite.DLiteStorageOpenError(self.content["detail"])

    def load(self, id=None):
        """Returns instance retrieved from HTTP GET."""
        s = self.options.single
        single = s if s == "auto" else dlite.asbool(s)
        return dlite.Instance.from_dict(self.content, id=id, single=single)

    # Note: untested method
    def save(self, inst):
        """Save instance to entity service.

        This requires that you have entities-service installed.

            pip install "git+https://github.com/SINTEF/entities-service.git#egg=project[cli]"

        """
        # We explicitly remove `tmpfile` in the finally statement to
        # avoid problems with file locking on Windows...
        with tempfile.NamedTemporaryFile(
            mode="wt", delete=False, suffix=".json"
        ) as f:
            tmpfile = f.name
        try:
            inst.save("json", tmpfile, "mode=w")
            subprocess.call(
                ["entities-service", "upload", "--file", tmpfile]
            )
        finally:
            os.remove(tmpfile)
