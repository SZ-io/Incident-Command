// Prepares an uploaded picture in the browser: a square JPEG of 256 by 256 pixels.

const TYPES = ["image/png", "image/jpeg", "image/webp"];
const FILE_MAX = 10 * 1024 * 1024;
const SIZE = 256;
const BACKGROUND = "#111821"; // behind transparent parts: --panel in style.css
const UNREADABLE = "This picture can't be read. Choose another one.";

/**
 * The largest centered square of the picture, as a blob. Drawing it again also drops
 * everything else in the file, such as the location of a photo.
 * An error has the text for the player.
 */
export async function prepare(file) {
  if (!TYPES.includes(file.type)) {
    throw new Error("Choose a PNG, JPEG or WebP picture.");
  }
  if (file.size > FILE_MAX) {
    throw new Error("This file is larger than 10 MB. Choose a smaller one.");
  }
  let picture;
  try {
    picture = await createImageBitmap(file); // turns a phone photo upright
  } catch {
    throw new Error(UNREADABLE);
  }
  const { width, height } = picture;
  const side = Math.min(width, height);
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = SIZE;
  const context = canvas.getContext("2d");
  context.fillStyle = BACKGROUND;
  context.fillRect(0, 0, SIZE, SIZE);
  context.imageSmoothingQuality = "high";
  const [left, top] = [(width - side) / 2, (height - side) / 2];
  context.drawImage(picture, left, top, side, side, 0, 0, SIZE, SIZE);
  picture.close();
  // Not WebP: Safari cannot write it.
  const blob = await new Promise((done) => canvas.toBlob(done, "image/jpeg", 0.9));
  if (!blob) throw new Error(UNREADABLE);
  return blob;
}
