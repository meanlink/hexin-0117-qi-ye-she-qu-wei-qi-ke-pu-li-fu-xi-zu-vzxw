# Persistent state

SQLite uses WAL and foreign keys. Each successful command writes one runtime event inside the same transaction as its domain changes. The audit process appends a deterministic digest to its ordered event chain without storing request bodies.

Each worker thread reuses its own SQLite connection via a thread-local pool; connections are never shared across threads, and a failed transaction closes and reopens the connection. `synchronous=NORMAL` keeps WAL commit atomicity while avoiding two fsyncs per transaction, which keeps millisecond-scale scheduling commands under their latency target. Only an operating-system crash (not an application error) can lose the last committed transaction.

The storage process creates a consistent SQLite backup and checks its integrity before atomically replacing `latest.snapshot`. Copy it outside the active volume before removing the volume. Restore to a separate database while the service is stopped, open the copy and run `PRAGMA integrity_check` before switching the configured path.

Schema initialization applies the root domain schema once. Ordered migration files are named by their intended application order and are applied under a write lock.
