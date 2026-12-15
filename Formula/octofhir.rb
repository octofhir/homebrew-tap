class Octofhir < Formula
  desc "Command-line tools for FHIR validation, queries and HTTP clients"
  homepage "https://github.com/octofhir/fhir-toolbox"
  version "0.1.1"
  license "Apache-2.0"

  on_macos do
    on_arm do
      url "https://github.com/octofhir/fhir-toolbox/releases/download/cli-v0.1.1/octofhir-aarch64-apple-darwin.tar.gz"
      sha256 "01869f94c8fd2321ccdc52639b2f01abef15b061bf83956c01af6b3554a255ba"
    end
    on_intel do
      url "https://github.com/octofhir/fhir-toolbox/releases/download/cli-v0.1.1/octofhir-x86_64-apple-darwin.tar.gz"
      sha256 "e27e5ddfffb80ae40114422d0a8badd9ee663b16225e9345a166c3dcbc6f4e01"
    end
  end

  on_linux do
    on_arm do
      url "https://github.com/octofhir/fhir-toolbox/releases/download/cli-v0.1.1/octofhir-aarch64-unknown-linux-gnu.tar.gz"
      sha256 "c25e32af9e4db609fa0f925118ed62d1d4910597ec9d1e1578d31616795af911"
    end
    on_intel do
      url "https://github.com/octofhir/fhir-toolbox/releases/download/cli-v0.1.1/octofhir-x86_64-unknown-linux-gnu.tar.gz"
      sha256 "8bef748669fabcc51df7da9eca3ccf53d9f47d0e23cf2ab905e2d3d893795cca"
    end
  end

  def install
    bin.install "octofhir"
    doc.install "README.md", "LICENSE", "NOTICE"
  end

  test do
    assert_match version.to_s, shell_output("#{bin}/octofhir --version")
    assert_match "validate", shell_output("#{bin}/octofhir --offline doctor --format json")
  end
end
