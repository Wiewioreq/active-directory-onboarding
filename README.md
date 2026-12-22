# Active Directory Onboarding

Modular Windows GUI for provisioning AD accounts, importing records from CSV, assigning groups and home folders, with audit logging and rollback handling.

## Running locally

```sh
python main.py
```

Requires Python, ldap3 and PyYAML; configure LDAP/TLS and deployment paths locally. Never test provisioning or rollback against a production directory first.

## Security

Configure placeholders locally; never commit secrets, generated reports or customer files. This source snapshot has undergone static review; integration and production tests have not been run.
