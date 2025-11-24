{
  description = "Playwright testing shell";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
  };

  outputs = { self, nixpkgs }: let
    system = "x86_64-linux";
    pkgs = import nixpkgs { inherit system; };
  in {
    devShells.${system}.default = pkgs.mkShell {
      PLAYWRIGHT_BROWSERS_PATH = "${pkgs.playwright-driver.browsers}";
      PLAYWRIGHT_SKIP_VALIDATE_HOST_REQUIREMENTS = "true";

      packages = with pkgs; [
        playwright-driver.browsers
              (python313.withPackages (
                ps: with ps; [
                  playwright
                  pyyaml
                  lxml
                  requests
                  beautifulsoup4
          ]
        ))
      ];

      shellHook = ''
        exec fish
      '';
    };
  };
}
