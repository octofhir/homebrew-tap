# OctoFHIR Homebrew tap

This tap distributes the [OctoFHIR CLI](https://github.com/octofhir/fhir-toolbox/tree/main/cli) for Apple Silicon and Intel Macs and for Linux on ARM64 and x86-64 with glibc. Homebrew installs a prebuilt executable. Rust and a local FHIR server are unnecessary.

## Install

The install command becomes available once the [first stable CLI release](https://github.com/octofhir/fhir-toolbox/releases?q=cli-v) has passed verification and the [sync workflow](https://github.com/octofhir/homebrew-tap/actions/workflows/sync.yml) has added `Formula/octofhir.rb`.

```sh
brew install octofhir/tap/octofhir
octofhir --version
octofhir --offline doctor --format json
```

If you already have an `octofhir` executable, check its location with `command -v octofhir` before installing. Avoid overwriting an existing installation.

To update an existing Homebrew installation, run the following commands.

```sh
brew update
brew upgrade octofhir/tap/octofhir
```

## Release verification

The workflow runs hourly and supports a manual run on the main branch. It selects the highest published stable `cli-vMAJOR.MINOR.PATCH` release in `octofhir/fhir-toolbox`. It ignores drafts, prereleases and the separate `v*` Toolbox releases.

For an upgrade the generator checks the release URLs, file sizes and [GitHub asset digests](https://docs.github.com/en/rest/releases/assets) for SHA256SUMS and all four archives. Each archive must also match the corresponding entry in SHA256SUMS and contain the executable, LICENSE, NOTICE and README.md. The checks establish consistency with the upstream GitHub release. They do not independently authenticate its publisher.

A read-only job installs and tests the formula on a fresh macOS runner with Rust absent from PATH. The job with write permission regenerates the formula and compares its SHA-256 to the tested version before pushing. Missing assets, checksum failures, downgrades and changes to an existing version block the update. If a published archive needs a correction, release a new CLI version.

## Development

Run the offline fixture tests with Python 3.9 or later and Ruby.

```sh
python3 -B scripts/test_sync.py
```

To generate the formula locally, authenticate GitHub CLI for read access and run `python3 scripts/sync.py`. With no stable CLI release and no existing formula, this leaves the repository unchanged. See the [Homebrew tap guide](https://docs.brew.sh/How-to-Create-and-Maintain-a-Tap) and [Formula Cookbook](https://docs.brew.sh/Formula-Cookbook) for the tap layout and formula DSL.
