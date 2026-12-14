"""Test plugin that only defines to_bytes() and from_bytes()."""

import dlite


class bufftest(dlite.DLiteStorageBase):
    """Test plugin that represents instances as byte-encoded json."""

    @classmethod
    def to_bytes(cls, inst, options=None):
        """Returns instance as bytes."""
        # Count the number of calls, such that the test can check that
        # Instance.to_bytes() only calls this method once.
        dlite._bufftest_to_bytes_calls = (
            getattr(dlite, "_bufftest_to_bytes_calls", 0) + 1
        )
        return str(inst).encode()

    @classmethod
    def from_bytes(cls, buffer, id=None, options=None):
        """Load instance from buffer."""
        return dlite.Instance.from_json(buffer.decode())
