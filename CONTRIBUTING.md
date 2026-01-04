# Contributing to Knowledge Manager Service

Thank you for your interest in contributing! This document provides guidelines for contributing to the project.

## 🌟 Ways to Contribute

- 🐛 Report bugs
- 💡 Suggest new features
- 📝 Improve documentation
- 🔧 Submit bug fixes
- ✨ Add new features
- 🧪 Write tests

## 🚀 Getting Started

### Prerequisites

- Python 3.11+
- Docker & Docker Compose
- Git

### Setup Development Environment

```bash
# 1. Fork and clone the repository
git clone https://github.com/yourusername/knowledge-manager-service.git
cd knowledge-manager-service

# 2. Create a virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt  # If available

# 4. Configure environment
cp .env.example .env
# Edit .env with your configuration

# 5. Start services
./start.sh

# 6. Run tests
./run_tests.sh
```

## 📋 Development Workflow

### 1. Create a Branch

```bash
# Create a feature branch
git checkout -b feature/your-feature-name

# Or a bugfix branch
git checkout -b fix/bug-description
```

### 2. Make Changes

- Write clean, readable code
- Follow the existing code style
- Add tests for new features
- Update documentation as needed

### 3. Test Your Changes

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific tests
pytest app/tests/unit/test_your_module.py

# Check code style
flake8 app/
black app/ --check
```

### 4. Commit Your Changes

Follow [Conventional Commits](https://www.conventionalcommits.org/):

```bash
# Format: <type>(<scope>): <subject>

git commit -m "feat(search): add semantic search endpoint"
git commit -m "fix(vectorization): resolve batch processing error"
git commit -m "docs(readme): update installation instructions"
git commit -m "test(recall): add unit tests for BM25 recall"
```

**Commit Types**:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `test`: Test additions or changes
- `refactor`: Code refactoring
- `perf`: Performance improvements
- `chore`: Build process or auxiliary tool changes

### 5. Push and Create Pull Request

```bash
# Push your branch
git push origin feature/your-feature-name

# Create a Pull Request on GitHub
```

## 🎯 Pull Request Guidelines

### Before Submitting

- [ ] Code follows project style guidelines
- [ ] Tests pass locally
- [ ] New features have tests
- [ ] Documentation is updated
- [ ] Commit messages follow conventions
- [ ] No merge conflicts

### PR Description Template

```markdown
## Description
Brief description of changes

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Testing
- [ ] Unit tests added/updated
- [ ] All tests passing
- [ ] Manual testing completed

## Checklist
- [ ] Code follows style guidelines
- [ ] Self-review completed
- [ ] Documentation updated
- [ ] No breaking changes (or documented)
```

## 🧪 Testing Guidelines

### Writing Tests

- Use `pytest` for all tests
- Place tests in `app/tests/`
- Follow naming convention: `test_*.py`
- Use fixtures for common setup
- Mock external dependencies

### Test Structure

```python
import pytest
from unittest.mock import Mock, AsyncMock, patch

@pytest.fixture
def mock_client():
    """Mock external client"""
    with patch('app.module.client') as mock:
        mock.method = AsyncMock(return_value=expected_result)
        yield mock

class TestYourModule:
    """Test suite for YourModule"""
    
    @pytest.mark.asyncio
    async def test_feature(self, mock_client):
        """Test specific feature"""
        # Arrange
        service = YourService()
        
        # Act
        result = await service.method()
        
        # Assert
        assert result == expected
        mock_client.method.assert_called_once()
```

### Coverage Requirements

- Aim for 80%+ coverage for new code
- Critical paths must have tests
- All public APIs must be tested

## 📝 Code Style

### Python Style Guide

Follow [PEP 8](https://peps.python.org/pep-0008/) with these specifics:

```python
# Use type hints
def process_document(doc_id: int, content: str) -> Dict[str, Any]:
    """Process document and return results.
    
    Args:
        doc_id: Document ID
        content: Document content
        
    Returns:
        Processing results dictionary
    """
    pass

# Use async/await for I/O operations
async def fetch_data(url: str) -> bytes:
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        return response.content

# Use dataclasses for data structures
from dataclasses import dataclass

@dataclass
class SearchResult:
    document_id: int
    score: float
    content: str
```

### Code Formatting

```bash
# Format code with black
black app/

# Sort imports with isort
isort app/

# Check with flake8
flake8 app/
```

## 📚 Documentation

### Docstring Format

Use Google-style docstrings:

```python
def calculate_score(distance: float, strategy: str = "cosine") -> float:
    """Calculate similarity score from distance.
    
    Args:
        distance: Raw distance value from vector database
        strategy: Scoring strategy, one of ["cosine", "euclidean"]
        
    Returns:
        Normalized similarity score between 0 and 1
        
    Raises:
        ValueError: If strategy is not supported
        
    Example:
        >>> calculate_score(0.5, "cosine")
        0.5
    """
    pass
```

### Documentation Updates

When adding features:
- Update API documentation in `docs/api/`
- Add usage examples
- Update README.md if needed
- Add entry to CHANGELOG.md

## 🐛 Bug Reports

### Before Reporting

- Check if the bug has already been reported
- Test with the latest version
- Gather relevant information

### Bug Report Template

```markdown
## Bug Description
Clear description of the bug

## To Reproduce
Steps to reproduce:
1. Go to '...'
2. Click on '...'
3. See error

## Expected Behavior
What should happen

## Actual Behavior
What actually happens

## Environment
- OS: [e.g., Ubuntu 22.04]
- Python: [e.g., 3.11.5]
- Docker: [e.g., 24.0.0]
- Version: [e.g., 2.0.0]

## Additional Context
- Error messages
- Screenshots
- Logs
```

## 💡 Feature Requests

### Feature Request Template

```markdown
## Feature Description
Clear description of the feature

## Use Case
Why is this feature needed?

## Proposed Solution
How should it work?

## Alternatives Considered
Other solutions you've considered

## Additional Context
- Examples
- References
- Mockups
```

## 📞 Questions?

- 💬 **Discussions**: [GitHub Discussions](https://github.com/yourusername/knowledge-manager-service/discussions)
- 🐛 **Issues**: [GitHub Issues](https://github.com/yourusername/knowledge-manager-service/issues)
- 📧 **Email**: your-email@example.com

## 📜 Code of Conduct

### Our Pledge

We are committed to providing a welcoming and inspiring community for all.

### Our Standards

**Examples of behavior that contributes to a positive environment:**
- Using welcoming and inclusive language
- Being respectful of differing viewpoints
- Gracefully accepting constructive criticism
- Focusing on what is best for the community
- Showing empathy towards other community members

**Unacceptable behavior:**
- Trolling, insulting/derogatory comments, and personal attacks
- Public or private harassment
- Publishing others' private information
- Other conduct which could reasonably be considered inappropriate

## 🙏 Thank You!

Your contributions make this project better. We appreciate your time and effort!

---

**Happy Contributing! 🎉**
