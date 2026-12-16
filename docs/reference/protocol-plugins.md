Protocol plugins
================

Protocol plugins transfer raw data to and from external resources, like
local files, web servers and zip archives.  This page lists the protocol
plugins that come with DLite, together with their options and
dependencies.  See [](../how-to/use-protocols.md) for how to use them, and
[](storage-plugins.md) for the storage plugins.

Protocol plugins are combined with storage plugins via `dlite.Instance.load()` and
`dlite.Instance.save()` or used directly via the `Protocol` class
(imported from the `dlite.protocol` module).  See [protocol plugins]
for details and examples.

| Protocol | Description | Requires | Key options |
|----------|-------------|----------|-------------|
| [file](#file-protocol) | Read/write local files (and directories) | — | `mode`, `url` |
| [http](#http-protocol) | Download/upload via HTTP(S) | requests | passed to `requests.request` |
| [sftp](#sftp-protocol) | Transfer via SFTP | paramiko | `username`, `password`, `port`, `key_type`, … |
| [zip](#zip-protocol) | Read/write files inside zip archives (with local cache for URLs) | — | `timeout`, `nocache` |

(file-protocol)=
## file

Opens a local file or directory.

| Option | Description |
|--------|-------------|
| `mode` | Combination of `r` (read), `w` (write) or `a` (append).  Defaults to `r` if `location` exists and `w` otherwise. |
| `url` | Whether `location` is an URL.  By default this is inferred from whether it starts with a scheme. |

(http-protocol)=
## http

Downloads/loads data via HTTP(S).  All options are passed as keyword
arguments to [requests].  A timeout of 1 second is added by default.

(sftp-protocol)=
## sftp

Transfers data via SFTP.  The location may be just a host name or fully
qualified as `username:password@host:port`.

| Option | Description |
|--------|-------------|
| `username` | User name. |
| `password` | Password. |
| `hostname` | Host name. |
| `port` | Port number (default: 22). |
| `key_type` | Key type for key-based authorisation. |

(zip-protocol)=
## zip

Reads/writes files inside zip archives.  If `location` is an URL, a
local cache is created and reused.

| Option | Description |
|--------|-------------|
| `timeout` | Number of seconds before timing out when downloading an URL. |
| `nocache` | If true and the location is an URL, download the zip file again even if a cache exists. |


Which plugins are available depends on how DLite was installed.  See
[Availability of plugins](storage-plugins.md#availability-of-plugins).


[protocol plugins]: ../how-to/use-protocols.md
[requests]: https://requests.readthedocs.io/
