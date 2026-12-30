Configure behavior changes
==========================
When new backward incompatible changes are implemented in DLite, the user will in
most cases get a warning of the form

> Warning: Behavior `<NAME>` is not configured. It will be enabled by default from v0.7.0. See https://sintef.github.io/dlite/how-to/configure-behavior.html for more info.

where `<NAME>` will be the name of the behavior that is going to be changed.

You can turn off this warning by configuring whether you want the old (deprecated) behavior or the new behavior by defining the environment variable `DLITE_BEHAVIOR_<NAME>`.

If `DLITE_BEHAVIOR_<NAME>` is defined without a value or its value is one of "true", ".true.", "on", "yes" or 1, the behavior change will be enabled.

If `DLITE_BEHAVIOR_<NAME>` is one of "false", ".false.", "off", "no" or 0, the behavior change will be disabled.

It is also possible to enable/disable all defined behavior changes by setting the environment variable `DLITE_BEHAVIOR`. This can be overwritten for individual behavior changes by setting `DLITE_BEHAVIOR_<NAME>`.

The scheduled behavior changes are listed in the [behavior table], with
the version each behavior was added in, the version from which it is
enabled by default and the version in which the old behavior is planned
to be removed.


[behavior table]: ../reference/behavior-table.md
