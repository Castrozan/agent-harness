# File over the line limit

Split it into modules that each do one thing. When two or more land in `scripts/`, `lib/`, `utils/` or a flat hooks
directory, give them a folder named for their domain, and reference that folder from Nix, not one file, so they resolve from
the same store path.
