import React, { useRef, useState } from "react";
import { FolderOpen, Loader2, UploadCloud } from "lucide-react";

export default function DropzoneUpload({
  title,
  subtitle,
  buttonLabel,
  accept,
  uploading,
  onFileSelected,
  icon: CustomIcon = UploadCloud,
}) {
  const inputRef = useRef(null);
  const [dragActive, setDragActive] = useState(false);

  const handleFiles = (files) => {
    if (!files || files.length === 0 || uploading) return;
    onFileSelected(files[0]);
  };

  return (
    <div
      onDragOver={(e) => {
        e.preventDefault();
        setDragActive(true);
      }}
      onDragLeave={(e) => {
        e.preventDefault();
        setDragActive(false);
      }}
      onDrop={(e) => {
        e.preventDefault();
        setDragActive(false);
        handleFiles(e.dataTransfer.files);
      }}
      className={`rounded-2xl border-2 border-dashed transition-all p-6 flex flex-col items-center justify-center text-center bg-white ${
        dragActive
          ? "border-teal-500 bg-teal-50/40"
          : "border-teal-200/90 hover:border-teal-400"
      }`}
    >
      <div className="w-12 h-12 rounded-2xl bg-teal-50 text-teal-600 flex items-center justify-center mb-3">
        {uploading ? (
          <Loader2 className="w-6 h-6 animate-spin" />
        ) : (
          <CustomIcon className="w-6 h-6" />
        )}
      </div>
      <h3 className="text-base font-semibold text-slate-900 mb-1">{title}</h3>
      <p className="text-xs text-slate-500 mb-4">{subtitle}</p>

      <input
        ref={inputRef}
        type="file"
        accept={accept}
        className="hidden"
        onChange={(e) => {
          handleFiles(e.target.files);
          e.target.value = "";
        }}
      />

      <button
        type="button"
        disabled={uploading}
        onClick={() => inputRef.current?.click()}
        className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 disabled:opacity-60 text-white text-sm font-medium shadow-xs transition cursor-pointer"
      >
        <FolderOpen className="w-4 h-4" />
        <span>{uploading ? "Uploading & Extracting..." : buttonLabel}</span>
      </button>
    </div>
  );
}
