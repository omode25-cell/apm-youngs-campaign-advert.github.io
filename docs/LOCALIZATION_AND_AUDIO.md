# Language and community audio module

This branch adds a language selector to the existing static site:

- English
- Standard Yorùbá
- Saki-area Yorùbá (draft wording; requires review by fluent Saki speakers)
- Deep/traditional Yorùbá (draft register; requires review by fluent elders and language editors)

## Translation quality

The Saki and deep-Yorùbá entries are starter copy, not certified dialect translations. Before publishing them as final, have at least two fluent local speakers review spelling, tone marks, idiom, respectful address and meaning. Keep English available as a fallback. Add approved translations to `site/assets/js/i18n.js`.

## Audio

The shared player expects an authorised, licensed community announcement at:

`site/assets/audio/wale-waves-community-announcement.mp3`

The recording is not included in this change because no audio file was supplied. Add the recording only after confirming the project has permission to publish it. The player is user-initiated (no autoplay) and is shared community information, not candidate-specific political advertising. Do not create separate targeted candidate ad playlists.

## Test

1. Open the deployed homepage and change the language selector.
2. Confirm the page remains usable on mobile and keyboard navigation works.
3. Add the approved audio file at the path above and test playback on mobile and desktop.
4. Confirm the Saki and deep-Yorùbá copy with local reviewers before merging.
