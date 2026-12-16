"use client";

import { ImageUp } from "lucide-react";
import { useRef, useState, type DragEvent } from "react";

import { ACCEPTED_TYPES } from "@/lib/image";

type SlipDropzoneProps = {
  onFile: (file: File) => void;
};

export function SlipDropzone({ onFile }: SlipDropzoneProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);

  function handleDrop(event: DragEvent<HTMLLabelElement>) {
    event.preventDefault();
    setDragging(false);
    const file = event.dataTransfer.files[0];
    if (file) onFile(file);
  }

  return (
    <label
      htmlFor="slip-file"
      onDragOver={(e) => {
        e.preventDefault();
        setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={handleDrop}
      data-dragging={dragging || undefined}
      className="flex cursor-pointer flex-col items-center justify-center gap-3 rounded-3xl border-2 border-dashed border-brand-200 bg-white px-6 py-16 text-center transition-colors hover:border-brand-400 hover:bg-brand-50/50 data-dragging:border-brand-500 data-dragging:bg-brand-50"
    >
      <span className="grid h-14 w-14 place-items-center rounded-2xl bg-brand-50 text-brand-600">
        <ImageUp className="h-7 w-7" aria-hidden />
      </span>
      <span className="font-semibold">Drop a slip here, or tap to choose</span>
      <span className="max-w-sm text-sm text-muted">
        A screenshot from K PLUS, SCB EASY, Krungthai NEXT or any Thai bank app, or a photo of a
        receipt. JPEG, PNG or WebP.
      </span>
      <input
        ref={inputRef}
        id="slip-file"
        type="file"
        accept={ACCEPTED_TYPES.join(",")}
        className="sr-only"
        onChange={(e) => {
          const file = e.target.files?.[0];
          if (file) onFile(file);
          e.target.value = ""; // allow choosing the same file again
        }}
      />
    </label>
  );
}
