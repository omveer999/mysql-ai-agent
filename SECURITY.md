# Security Policy

## Supported Versions

We release patches for security vulnerabilities. Which versions are eligible for receiving such patches depends on the CVSS v3.0 Rating:

| Version | Supported          |
| ------- | ------------------ |
| Latest  | :white_check_mark: |
| < Latest | :x:                |

## Reporting a Vulnerability

Please report (suspected) security vulnerabilities by opening a [security advisory](https://github.com/omveer999/mysql-ai-agent/security/advisories/new) on GitHub. You will receive a response within 48 hours. If the issue is confirmed, we will release a patch as soon as possible depending on complexity but historically within a few days.

## Security Best Practices

This project handles sensitive data (database credentials, API keys). Please:

- Never commit API keys or database passwords
- Use environment variables for sensitive configuration
- Report security issues privately before public disclosure
- Keep dependencies up to date

