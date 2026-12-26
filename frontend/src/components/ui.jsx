import { useEffect, useRef } from "react";

export const Logo = ({ light }) => (
  <span className={`flex items-center gap-2.5 text-xl font-bold tracking-tight ${light ? "text-white" : ""}`}>
    <img src="/favicon.svg" alt="" className="size-8" />IntelliDocs
  </span>
);

export const Spinner = ({ label, full }) => (
  <span role="status" className={full ? "grid h-dvh place-items-center" : "inline-flex items-center gap-2"}>
    <span className={`${full ? "size-8" : "size-4"} animate-spin rounded-full border-2 border-line border-t-green`} />
    <span className={full ? "sr-only" : ""}>{label}</span>
  </span>
);

export const Alert = ({ children }) => <p role="alert" className="rounded-lg bg-[#fbeaea] px-4 py-3 text-danger">{children}</p>;

export function Confirm({ title, children, action, onConfirm, onClose }) {
  const box = useRef(null);
  useEffect(() => {
    if (!box.current.open) box.current.showModal();
  }, []);
  return (
    <dialog ref={box} onClose={onClose} className="m-auto w-[min(27rem,calc(100vw-2rem))] rounded-xl p-6 text-ink backdrop:bg-ink/50">
      <h2 className="text-lg font-bold">{title}</h2>
      <p className="mt-2 text-soft">{children}</p>
      <div className="mt-6 flex justify-end gap-3">
        <button type="button" className="btn-plain" onClick={onClose}>Cancel</button>
        <button type="button" className="btn bg-danger hover:bg-[#8a2020]" onClick={() => { onConfirm(); onClose(); }}>{action}</button>
      </div>
    </dialog>
  );
}
