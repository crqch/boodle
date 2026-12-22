# boodle

A Blood-language spike of [Noodle](../noodle)'s Moodle client and authentication layer.

The network layer shells out to `curl` (system TLS) instead of using Blood's
pre-alpha, unaudited `pkg/tls`; secrets travel over `curl --config -` on stdin,
never in argv or on disk.

Status: work in progress.
