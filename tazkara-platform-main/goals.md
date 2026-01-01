# TAZKARA Foundation

## Goal
Establish the foundational repository structure for **TAZKARA** with separate frontend (React Native) and backend (FastAPI) repositories. Set up development tooling, code quality standards, and CI/CD pipelines. Developers should be able to clone either repo and start development immediately with proper linting, formatting, and testing infrastructure in place.

This is the foundation for all development work across both repositories.

---

## Scope

### Backend Repository (`tazkara-platform`)

- FastAPI project structure with "Hello World" API
- Python 3.11+ with virtual environment setup
- Docker configuration for local development
- Linting: Black, Flake8, isort
- Type checking: mypy
- Pre-commit hooks
- pytest setup with sample tests
- CI/CD pipeline (GitHub Actions)
- Environment configuration (`.env.example`)
- README with setup instructions

### General

- GitHub organization/repos created with proper access
- Branch protection rules configured
- Issue/PR templates
- Contributing guidelines

---

## Success Criteria

### Backend Repository

- [ ] Developer can clone repo and run `docker-compose up` to start FastAPI server
- [ ] Backend accessible at `http://localhost:8000` with API docs at `/docs`
- [ ] Health check endpoint `/api/health` returns 200 OK
- [ ] All linting/formatting checks pass locally
- [ ] Pre-commit hooks block commits with code quality issues
- [ ] Sample tests run successfully with pytest
- [ ] CI pipeline runs on PR and validates code quality + tests
- [ ] README clearly documents setup steps

### Both Repositories

- [ ] Team members have appropriate access (read/write)
- [ ] Branch protection requires PR reviews before merge
- [ ] Issue and PR templates are working
- [ ] All CI checks must pass before merge
