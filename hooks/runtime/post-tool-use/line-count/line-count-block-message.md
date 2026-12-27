# A file went over the line limit

Split it into modules that each do one thing. When the split puts two or more related files into `scripts/`, `lib/`,
`utils/` or a flat hooks directory, give them a subfolder named for their domain, and reference that folder from nix by
the directory, not by the single entry file, so the siblings resolve from the same store path.
