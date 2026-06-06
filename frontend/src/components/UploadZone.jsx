import { useCallback, useState } from "react";

export default function UploadZone({ onText }) {
  const [drag, setDrag] = useState(false);

  const handleFile = useCallback(
    (file) => {
      if (!file || !file.type.startsWith("text")) return;
      const reader = new FileReader();
      reader.onload = () => onText?.(String(reader.result).slice(0, 12000));
      reader.readAsText(file, "UTF-8");
    },
    [onText]
  );

  return (
    <div
      role="button"
      tabIndex={0}
      onDragEnter={(e) => {
        e.preventDefault();
        setDrag(true);
      }}
      onDragLeave={() => setDrag(false)}
      onDragOver={(e) => e.preventDefault()}
      onDrop={(e) => {
        e.preventDefault();
        setDrag(false);
        const f = e.dataTransfer.files[0];
        handleFile(f);
      }}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") document.getElementById("file-input")?.click();
      }}
      className={`cursor-pointer rounded-2xl border-2 border-dashed p-10 text-center transition-all duration-500 ease-out ${
        drag
          ? "border-healing-sky/50 bg-white/70 shadow-soft-md dark:border-healing-sky/35 dark:bg-slate-800/55"
          : "border-white/60 bg-white/40 hover:border-healing-mint/40 hover:bg-white/55 dark:border-white/12 dark:bg-slate-900/35 dark:hover:bg-slate-800/45"
      } backdrop-blur-md`}
    >
      <input
        id="file-input"
        type="file"
        accept=".txt,text/plain"
        className="hidden"
        onChange={(e) => handleFile(e.target.files?.[0])}
      />
      <div className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-healing-mint/25 dark:bg-healing-sky/15" aria-hidden>
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" className="text-healing-sky/80 dark:text-healing-sky/50">
          <path
            d="M12 5v14M5 12l7 7 7-7"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      </div>
      <p className="text-sm font-medium text-healing-muted">把写好的小文件轻轻放进来，或点下面选择</p>
      <button
        type="button"
        onClick={(e) => {
          e.stopPropagation();
          document.getElementById("file-input")?.click();
        }}
        className="mt-4 text-sm font-medium text-healing-sky/85 underline decoration-healing-mint/40 underline-offset-4 transition-all duration-500 hover:text-healing-text dark:text-healing-sky/55"
      >
        从本机选一份文字
      </button>
    </div>
  );
}
