class Octofhir < Formula
  desc "Command-line tools for FHIR validation, queries and HTTP clients"
  homepage "https://github.com/octofhir/fhir-toolbox"
  version "0.1.0"
  license "Apache-2.0"

  on_macos do
    on_arm do
      url "https://github.com/octofhir/fhir-toolbox/releases/download/cli-v0.1.0/octofhir-aarch64-apple-darwin.tar.gz"
      sha256 "553fdcdb2904bf9e91a776c2a18a42c3983fdd792e7f408ec83bc2549bcb1632"
    end
    on_intel do
      url "https://github.com/octofhir/fhir-toolbox/releases/download/cli-v0.1.0/octofhir-x86_64-apple-darwin.tar.gz"
      sha256 "bcd300ce4bad21c61ba6d0e3701751f70105d64a71eb2692834bfdf27115c86f"
    end
  end

  on_linux do
    on_arm do
      url "https://github.com/octofhir/fhir-toolbox/releases/download/cli-v0.1.0/octofhir-aarch64-unknown-linux-gnu.tar.gz"
      sha256 "1a6289af3925ccd9346df219c9c7d30ad10800196a9a62a837be350602991fac"
    end
    on_intel do
      url "https://github.com/octofhir/fhir-toolbox/releases/download/cli-v0.1.0/octofhir-x86_64-unknown-linux-gnu.tar.gz"
      sha256 "474c6dfa476adb3f40db32fa1a551ed9f233fa3e679e2ed40461dfa18cdb06df"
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
