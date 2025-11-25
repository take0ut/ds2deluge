# Distribution Guide for DS2Deluge

This document explains how to distribute DS2Deluge via PyPI and standalone installers.

## Quick Start

### For End Users
1. Download from [Releases](https://github.com/yourusername/ds2deluge/releases)
2. Or install via: `pip install ds2deluge`

### For Developers
See below for building and publishing instructions.

---

## Building Standalone Installers

### Prerequisites
```bash
pip install pyinstaller
```

### Build Locally

**macOS/Linux:**
```bash
./build_installers.sh
```

**Windows:**
```bash
build_installers.bat
```

Output will be in `dist/` folder.

### Manual Build
```bash
# CLI version
pyinstaller ds2deluge.spec

# GUI version
pyinstaller ds2deluge-gui.spec
```

---

## Publishing to PyPI

### First Time Setup

1. Create accounts:
   - [PyPI](https://pypi.org/account/register/)
   - [TestPyPI](https://test.pypi.org/account/register/) (for testing)

2. Install tools:
   ```bash
   pip install build twine
   ```

### Manual Publishing

1. **Update version** in [pyproject.toml](pyproject.toml):
   ```toml
   version = "1.0.1"
   ```

2. **Build the package:**
   ```bash
   python -m build
   ```

3. **Test on TestPyPI** (optional but recommended):
   ```bash
   twine upload --repository testpypi dist/*
   ```

   Then test install:
   ```bash
   pip install --index-url https://test.pypi.org/simple/ ds2deluge
   ```

4. **Upload to PyPI:**
   ```bash
   twine upload dist/*
   ```

5. **Verify:**
   ```bash
   pip install ds2deluge
   ds2deluge --help
   ```

---

## Automated Publishing via GitHub Actions

### Setup PyPI Trusted Publishing (Recommended)

This allows GitHub Actions to publish without API tokens.

1. Go to [PyPI Trusted Publishers](https://pypi.org/manage/account/publishing/)
2. Click "Add a new publisher"
3. Fill in:
   - **PyPI Project Name:** `ds2deluge`
   - **Owner:** `yourusername`
   - **Repository name:** `ds2deluge`
   - **Workflow name:** `publish-pypi.yml`
   - **Environment name:** `pypi`

4. Click "Add"

### Create a Release

The workflows will automatically:
- Build installers for Windows, macOS, and Linux
- Publish to PyPI

**Option 1: Via Git Tags**
```bash
# Update version in pyproject.toml first!
git tag v1.0.0
git push origin v1.0.0
```

**Option 2: Via GitHub UI**
1. Go to your repository on GitHub
2. Click "Releases" → "Create a new release"
3. Create a new tag (e.g., `v1.0.0`)
4. Fill in release notes
5. Click "Publish release"

### What Happens Automatically

1. **On tag push** (`v*`):
   - [build-installers.yml](.github/workflows/build-installers.yml) runs
   - Builds Windows, macOS, Linux executables
   - Creates GitHub release with artifacts

2. **On release published**:
   - [publish-pypi.yml](.github/workflows/publish-pypi.yml) runs
   - Builds Python package
   - Publishes to PyPI

---

## Workflow Files

### [.github/workflows/build-installers.yml](.github/workflows/build-installers.yml)
- Builds standalone executables for all platforms
- Runs on version tags or manual trigger
- Uploads artifacts to GitHub Releases

### [.github/workflows/publish-pypi.yml](.github/workflows/publish-pypi.yml)
- Publishes Python package to PyPI
- Runs when a GitHub release is published
- Uses trusted publishing (no tokens needed)

---

## Version Management

Always update the version in these places:
1. [pyproject.toml](pyproject.toml) - `version = "x.y.z"`
2. Git tag - `vx.y.z`

Follow [Semantic Versioning](https://semver.org/):
- `1.0.0` - Major release (breaking changes)
- `1.1.0` - Minor release (new features)
- `1.0.1` - Patch release (bug fixes)

---

## Testing Before Release

### Test PyPI Package
```bash
# Build
python -m build

# Test locally
pip install dist/ds2deluge-*.whl

# Test commands
ds2deluge --help
ds2deluge-gui
```

### Test Installers
```bash
# Build
./build_installers.sh  # or build_installers.bat on Windows

# Test executables
./dist/ds2deluge --help
./dist/DS2Deluge.app  # macOS
```

---

## Troubleshooting

### PyInstaller Issues

**Import errors:**
- Add missing modules to `hiddenimports` in `.spec` files

**Large file size:**
- Review `excludes` in `.spec` files
- Consider splitting CLI and GUI

**macOS app won't open:**
- Code signing may be required for distribution
- Users can right-click → Open to bypass Gatekeeper

### PyPI Upload Fails

**Authentication error:**
- Use trusted publishing (recommended)
- Or create API token at pypi.org

**Package already exists:**
- Increment version number in `pyproject.toml`
- PyPI doesn't allow overwriting versions

**Import fails after install:**
- Check `[project.scripts]` in `pyproject.toml`
- Verify module paths match your file structure

---

## Distribution Checklist

Before creating a release:

- [ ] Update version in `pyproject.toml`
- [ ] Update `CHANGELOG` section in README.md
- [ ] Test package locally: `python -m build && pip install dist/*.whl`
- [ ] Test CLI: `ds2deluge --help`
- [ ] Test GUI: `ds2deluge-gui`
- [ ] Build installers: `./build_installers.sh`
- [ ] Test standalone executables
- [ ] Commit all changes
- [ ] Create git tag: `git tag vX.Y.Z`
- [ ] Push tag: `git push origin vX.Y.Z`
- [ ] Create GitHub release
- [ ] Verify PyPI upload
- [ ] Test install from PyPI: `pip install ds2deluge`

---

## Additional Resources

- [Python Packaging Guide](https://packaging.python.org/)
- [PyInstaller Documentation](https://pyinstaller.org/)
- [GitHub Actions Documentation](https://docs.github.com/en/actions)
- [Trusted Publishing Guide](https://docs.pypi.org/trusted-publishers/)
