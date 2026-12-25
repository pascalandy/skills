# Backup guide

## Overview

Our backup system was chosen in 2021 after a comparison of five vendors. The comparison took three months.

## Information

The restore is performed by the operator. It overwrites the current database. Run `restore --latest`.

## More information

This guide is for the on-call engineer who restores the database during an outage. Before the restore, stop the server with `service stop app`.

## Other

After the restore, start the server. Utilization of the status page is recommended for verification purposes.
