# Contributing Guidelines

## Development Setup

1. **Install dependencies**:
```bash
npm run setup
```

2. **Create a feature branch**:
```bash
git checkout -b feature/your-feature-name
```

3. **Make changes and test**:
```bash
npm run test
npm run lint
```

4. **Commit with clear messages**:
```bash
git commit -m "feat: add new feature description"
```

## Code Style

### TypeScript/JavaScript
- Use strict mode
- ESLint and Prettier are configured
- Run before committing: `npm run format && npm run lint`

### Python
- Follow PEP 8
- Type hints required (mypy compatible)
- Format: `black`, `isort`

### Commit Messages
- Use conventional commits: `feat:`, `fix:`, `docs:`, `test:`, `refactor:`
- Example: `feat: add data validation to ingestion lambda`
- Be descriptive and reference issues when applicable

## Testing Requirements

- **Unit Tests**: Required for all business logic
- **Integration Tests**: Required for AWS service interactions
- **Minimum Coverage**: 80% code coverage
- **Before PR**: `npm run test` must pass

## Pull Request Process

1. Update tests for new functionality
2. Run full test suite: `npm run test`
3. Update documentation if needed
4. Ensure linting passes: `npm run lint`
5. Request review from maintainers
6. Address feedback and squash commits if needed

## Architecture Decisions

If making significant architectural changes:
1. Create an Architecture Decision Record (ADR) in `docs/architecture/adr/`
2. Include:
   - Problem/Context
   - Decision
   - Consequences
   - Alternatives considered
3. Get team approval before implementation

## Reporting Issues

- Use GitHub Issues with clear title and description
- Include:
  - Steps to reproduce
  - Expected behavior
  - Actual behavior
  - Environment details (AWS region, Python/Node version, etc.)
  - Relevant logs/error messages

## Performance Guidelines

- Lambda functions should execute in < 5 seconds for typical workloads
- Keep package size < 50MB (uncompressed)
- Optimize data transformations for Parquet format
- Use pagination for DynamoDB queries > 1MB

---

Thank you for contributing!
