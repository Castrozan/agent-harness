---
name: youtube
description: Create and edit YouTube playlists with youtube-cli through the YouTube Data API v3. Use for playlist changes only; search, read and transcribe YouTube through the browser skill's OpenCLI.
---

### Overview

Use `youtube-cli` for playlist changes. Search YouTube, read a video and get its transcript as
[OpenCLI](../../workstation/browser/references/opencli.md#reading-a-site) describes.

### Setup trap

OAuth2 credentials needed for playlist operations only. Create OAuth 2.0 Client ID (Desktop application) in Google Cloud
Console with YouTube Data API v3 enabled. Save to ~/.config/youtube-cli/credentials.json. First playlist command opens
browser for authorization: must use headed mode.
