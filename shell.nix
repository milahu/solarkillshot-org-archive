{ pkgs ? import <nixpkgs> {} }:

with pkgs;

mkShell {

  # fix: RuntimeError: No suitable chromium executable found on the system
  # https://github.com/NixOS/nixpkgs/issues/268004
  PLAYWRIGHT_BROWSERS_PATH = "${pkgs.playwright-driver.passthru.browsers}";

  buildInputs = [
    nur.repos.milahu.circle-so-scraper
  ];

}
