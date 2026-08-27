# Security Policy

## Supported Versions

We release security updates and patches for the following versions of Nexus ERP:

| Version | Supported          |
| ------- | ------------------ |
| 1.0.x   | :white_check_mark: |
| < 1.0   | :x:                |

## Reporting a Vulnerability

The Nexus ERP team takes security seriously. If you discover a security vulnerability, please follow responsible disclosure guidelines:

1. **Do NOT open a public GitHub issue.**
2. Send an email with vulnerability details to `security@nexuserp.local` (or designated internal security contact).
3. Include detailed reproduction steps, payload examples, and potential impact.
4. The security team will acknowledge receipt within 48 hours and provide a remediation timeline.

## Security Practices in Nexus ERP

- **Zero Hardcoded Secrets**: All credentials, tokens, and database keys are managed via environment variables.
- **Granular RBAC**: All business views and API endpoints validate user roles and permissions server-side.
- **CSRF & XSS Protection**: Standard Django CSRF middleware and automatic HTML escaping are enforced across all templates.
- **Strict SQL Injection Prevention**: All queries utilize Django's parameterized ORM.
- **Comprehensive Audit Trail**: Sensitive operations (logins, financial transactions, permission edits, data deletions) are captured in the immutable audit log.
- **Input Validation**: Robust form validators and serializer constraints on all input data.
- **License Integrity**: Continuous dependency scanning against prohibited licenses (zero GPL, zero Apache).
