# Contributing Guide

Thank you for considering contributing to the NB-Whisper Transcription API!

## How to Contribute

### Reporting Bugs

If you find a bug, please open an issue with:
- Description of the bug
- Steps to reproduce
- Expected vs actual behavior
- Environment details (OS, Python version, etc.)

### Suggesting Enhancements

Feature requests are welcome! Please open an issue describing:
- The problem you're trying to solve
- Your proposed solution
- Any alternatives you've considered

### Pull Requests

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Test your changes thoroughly
5. Commit with clear messages (`git commit -m 'Add amazing feature'`)
6. Push to your branch (`git push origin feature/amazing-feature`)
7. Open a Pull Request

## Development Setup

```bash
# Clone your fork
git clone https://github.com/yourusername/whisper-server.git
cd whisper-server

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run tests
python test_api.py

# Run the server
python main.py
```

## Code Style

- Follow PEP 8 style guide
- Use type hints where appropriate
- Add docstrings to functions and classes
- Keep functions small and focused
- Write self-documenting code

## Testing

Before submitting a PR:
1. Test locally with `python main.py`
2. Test with Docker: `docker build -t whisper-server . && docker run -p 8000:8000 whisper-server`
3. Test the API endpoints with the test script or curl

## Commit Message Guidelines

Use clear, descriptive commit messages:
- `feat: add support for streaming audio`
- `fix: handle empty audio files`
- `docs: update deployment guide`
- `refactor: simplify error handling`
- `test: add unit tests for transcription`

## Questions?

Feel free to open an issue for any questions about contributing!

