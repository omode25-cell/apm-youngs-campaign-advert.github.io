# Subject image library

The landing page currently uses the 21 photographs already stored in the repository root. They do not need to be copied into this folder.

The photo loader uses an explicit file list in `site/assets/js/main.js`, shuffles the available photographs on each page load, and assigns them across the supported image sections/cards without repeating a photo until all 21 have been used.

For future additions, place approved photographs in this folder and update the `subjectPhotoFiles` list in `site/assets/js/main.js` with each exact relative path. Supported formats include JPEG, PNG and WebP.

## Image composition

- Prefer a clear subject with the face toward the RIGHT side of the frame.
- Keep text on the LEFT; the site applies a dark-to-transparent gradient for readability.
- Use landscape or portrait photos with a 1200–2000 px long edge where practical.
- Keep the original image credit/source record.
- Avoid duplicate photographs and do not upload sensitive personal photographs without permission.
