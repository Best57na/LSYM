// Shrink photos in the browser before upload: phone photos are often 3-12 MB, while the
// backend (a Vercel Function) accepts at most ~4 MB. Re-encoding also strips EXIF
// metadata such as GPS location, so less personal data leaves the device.

const MAX_EDGE = 1600; // px; plenty for reading slip text
const QUALITY = 0.85;

export const ACCEPTED_TYPES = ["image/jpeg", "image/png", "image/webp", "image/gif"];

export class ImageError extends Error {}

export async function prepareSlipImage(file: File): Promise<Blob> {
  if (!file.type.startsWith("image/")) {
    throw new ImageError("Choose an image file (JPEG, PNG or WebP).");
  }

  let bitmap: ImageBitmap;
  try {
    bitmap = await createImageBitmap(file, { imageOrientation: "from-image" });
  } catch {
    throw new ImageError(
      "This browser can't open that image. Take a screenshot of the slip or save it as JPEG.",
    );
  }

  const scale = Math.min(1, MAX_EDGE / Math.max(bitmap.width, bitmap.height));
  const width = Math.round(bitmap.width * scale);
  const height = Math.round(bitmap.height * scale);

  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d");
  if (!ctx) throw new ImageError("Could not process the image.");
  // White background so transparent PNG screenshots don't turn black as JPEG.
  ctx.fillStyle = "#fff";
  ctx.fillRect(0, 0, width, height);
  ctx.drawImage(bitmap, 0, 0, width, height);
  bitmap.close();

  const blob = await new Promise<Blob | null>((resolve) =>
    canvas.toBlob(resolve, "image/jpeg", QUALITY),
  );
  if (!blob) throw new ImageError("Could not process the image.");
  return blob;
}
