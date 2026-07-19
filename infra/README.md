# CareFlow infrastructure

Reserved for reproducible local and cloud deployment configuration.

Planned scope:

- Local SQLite/Postgres development services.
- LiveKit agent deployment configuration.
- Database migrations and backup/restore verification.
- Managed secret references; never plaintext credentials.
- Budget, concurrency, rate, and maximum-call-duration controls.
- Synthetic monitoring and rollback procedures.

Kubernetes, Kafka, Redis, and multi-region infrastructure are excluded until
measured scale or reliability requirements justify them.
