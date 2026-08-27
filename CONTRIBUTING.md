# Contributing to Nexus ERP

Thank you for your interest in contributing to Nexus ERP!

## Code of Conduct

All contributors and maintainers are expected to maintain a professional, collaborative, and inclusive environment.

## Development Workflow

1. **Architecture & Standards**:
   - Write clean, modular, and maintainable Python 3.12+ and Django code.
   - Separate business logic into domain services (`services.py`) and keep views focused on presentation.
   - Use normalized relational models with strict constraints and transactions.
   - Maintain humanized, understandable code structure with meaningful variable and function names.

2. **License Compliance**:
   - All third-party dependencies must have permissive licenses (MIT, BSD, ISC, PSF).
   - Strictly NO GPL or Apache-2.0 dependencies.
   - Run `python scripts/check_licenses.py` to verify dependencies before committing.

3. **Testing**:
   - Every module, service, and workflow must be accompanied by unit, integration, and workflow tests.
   - Run test suite: `pytest` or `python manage.py test`.

4. **Line Count & Quality Auditing**:
   - Run `python scripts/count_loc.py` to inspect repository code metrics and module breakdowns.

5. **Submitting Changes**:
   - Ensure all tests pass.
   - Update documentation under `documentation/` if modifying or adding business capabilities.
   - Never commit sensitive secrets or `.env` files.
