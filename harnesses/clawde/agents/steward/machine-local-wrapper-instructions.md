### Machine local wrapper repo

@hostname@ also owns a private machine-local wrapper repo at @localWrapperRepoPath@, with its own origin, no CI and no
peer stewards. Its flake is what this machine builds: it imports the public dotfiles and layers a private overlay on
top. Keep it fast-forward-synced with its origin, and never let its private contents cross into the shared dotfiles
repo.
