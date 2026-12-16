# Community audio asset

The site has a Wale Waves community announcement player, but no recording is bundled by default.
Do not substitute unrelated music. The project owner must supply an authorised MP3 recording.

From the repository root in Google Colab or Python:

```bash
python scripts/install_community_audio.py --project /content/ibadan-workspace --audio /content/authorised-recording.mp3
```

To update an existing ZIP without extracting it manually:

```bash
python scripts/install_community_audio.py --zip /content/ibadan-anthem.zip --audio /content/authorised-recording.mp3
```

The script validates the MP3 signature, copies it to
`site/assets/audio/wale-waves-community-announcement.mp3`, activates the player
source in `site/assets/js/i18n.js`, and creates a refreshed ZIP. After installing
the track in a Git clone, commit and push the new audio file and activated player
source to `main` to publish playback on GitHub Pages.

Without the MP3, the player remains visibly unavailable and does not request a
missing file or produce a misleading playback state.
