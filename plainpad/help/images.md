# Images and Pasting

Plainpad keeps pictures in the `data/images/` folder, next to the
`data/notes/` folder that holds your notes. To back up or move your
notes with their pictures, copy the whole `data` folder; copying only
`data/notes/` leaves the pictures behind. On a Mac, use Cmd wherever
this page says Ctrl.

## Pasting a picture

Click in the **Edit** tab where the picture should go, then:

- **Ctrl+V** a screenshot (from the Snipping Tool, Print Screen, or any
  screenshot program).
- **Ctrl+V** image files you copied in Explorer or Finder. Several files
  at once work too.
- **Ctrl+V** a picture you copied in a web browser with right-click >
  **Copy image**.
- Or **drag** image files, or a picture from a web page, into the editor.

The Edit tab then shows a link like
`![](../images/3fa9c2e17b04d6a1.png)`. Switch to the **View** tab
(Ctrl+E) to see the picture itself.

## Pasting from Word, Outlook, or a web page

To keep the formatting and the pictures, use **Edit > Paste Formatted**
(**Ctrl+Shift+V**). Headings, bold, lists, links, and tables become
markdown, and each picture is copied into `data/images/`.

- A picture that cannot be fetched, such as one behind a Gmail login,
  stays in the note as a link to where it came from. The status bar says
  how many were missed.
- Plain **Ctrl+V** pastes formatted text as plain text, so pasted code
  is never reformatted.

## What gets kept

- An exact copy of each picture goes into the `data/images/` folder. It
  is never converted, so an animated GIF stays animated.
- These formats are accepted, up to **20 MB** each: **PNG**, **JPEG**,
  **GIF**, **WebP**, **SVG** (and compressed **SVGZ**), **BMP**,
  **ICO**, **CUR**, **TIFF**, **ICNS**, **PBM/PGM/PPM**, **XPM**,
  **XBM**, and, when the file name ends in `.tga` or `.wbmp`, **TGA**
  and **WBMP**. Anything else is refused, and the status bar says why.
- View, Word and rich copy show some of these through a PNG copy made
  on the fly. The stored file is never changed.
- An SVG that points at anything outside itself (a file, a network
  share, a web address, a script) never gets a PNG copy, so drawing it
  cannot read other files. Word shows its alt text in brackets instead,
  and rich copy keeps its link.
- A browser's Copy image only puts a still frame on the clipboard, so
  Plainpad downloads the original picture when it knows where it came
  from. If that download fails, or you paste a screenshot, the picture
  is kept as a still PNG, so an animated GIF copied that way stops
  moving. Drag the GIF file in instead to keep it animated.
- Pasting the same picture twice, even into two notes, keeps one file.

## Using a picture in more than one note

Copy its link from one note and paste it into another. Deleting a link
removes the picture from that note only; the file stays, so undo and
other notes keep working.

## Cleaning up

**File > Clean Up Unused Images** moves every picture that no note links
to into `data/trash/images/`. Nothing is ever erased.

## Copying pictures out

- In the **View** tab, right-click a picture and choose **Copy image**.
  This copies the picture itself, so it can be pasted into other
  programs, and a GIF stays animated.
- **Edit > Copy Note as Rich Text** (Ctrl+Shift+C) copies the whole note,
  pictures included, for pasting into email or documents.
- **Gmail** drops pictures that arrive mixed in with text. Paste the text
  first, then copy each picture with **Copy image** and paste it on its
  own.
