// Keep camera images within the free deployment's four-megapixel limit.
export async function prepareInvoicePhoto(photo: File): Promise<File> {
  const url = URL.createObjectURL(photo);
  try {
    const image = new Image();
    image.src = url;
    await image.decode();
    const { naturalWidth: width, naturalHeight: height } = image;
    if (!width || !height) throw new Error("Photo vide.");

    const scale = Math.min(1, Math.sqrt(4_000_000 / (width * height)), 2500 / Math.max(width, height));
    const canvas = document.createElement("canvas");
    canvas.width = Math.max(1, Math.floor(width * scale));
    canvas.height = Math.max(1, Math.floor(height * scale));
    const context = canvas.getContext("2d");
    if (!context) throw new Error("Conversion indisponible.");
    context.fillStyle = "#fff";
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.drawImage(image, 0, 0, canvas.width, canvas.height);
    const blob = await new Promise<Blob>((resolve, reject) => {
      canvas.toBlob((result) => result ? resolve(result) : reject(new Error("Conversion impossible.")), "image/jpeg", 0.92);
    });
    if (blob.size > 20 * 1024 * 1024) throw new Error("Photo trop volumineuse.");
    return new File([blob], `facture-photo-${Date.now()}.jpg`, { type: "image/jpeg" });
  } finally {
    URL.revokeObjectURL(url);
  }
}
