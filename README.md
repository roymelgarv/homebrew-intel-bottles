# homebrew-intel-bottles

Homebrew bottles (`sequoia`, x86_64) for an Intel Mac, built on GitHub Actions `macos-15-intel`
runners only when homebrew/core no longer ships an Intel bottle for the current version.

## How it works

- `packages.txt`: the formulae to keep bottled. Runtime dependencies are added automatically.
- `.github/workflows/bottles.yml`: runs daily (and by hand). It builds only what has no usable
  official bottle and is not in `index.json` at the current version.
- Bottles go to the [`bottles` release](../../releases/tag/bottles); `index.json` records each
  version, asset name and SHA-256.

Build tools (Rust, Go, CMake, pandoc) come from the runner or upstream releases, not from Homebrew.
