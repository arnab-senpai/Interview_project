import React, { useState } from "react";
import { Dialog } from "@base-ui/react/dialog";
import { NotebookPen, X } from "lucide-react";
import { SourceNotes } from "./SourceNotes";

/** A button that opens the notes on a problem or a plan day in a side sheet (a bottom sheet on phones). */
export const NotesSheetButton: React.FC<{
  kind: "problem" | "day";
  sourceId: string;
  sourceTitle: string;
  /** Text on the button; without it the button is an icon. */
  label?: string;
  className?: string;
  emptyHint?: string;
  /** Open with a blank note ready to type in, when there are none yet. */
  startOpen?: boolean;
}> = ({ kind, sourceId, sourceTitle, label, className, emptyHint, startOpen }) => {
  const [open, setOpen] = useState(false);
  return (
    <Dialog.Root open={open} onOpenChange={setOpen}>
      <Dialog.Trigger
        className={className ?? (label ? "btn-secondary prep-log-btn" : "icon-btn notes-row-btn")}
        aria-label={label ? undefined : `Notes on ${sourceTitle}`}
        title={label ? undefined : "Your notes on this"}
      >
        <NotebookPen size={13} aria-hidden />
        {label && <span>{label}</span>}
      </Dialog.Trigger>
      <Dialog.Portal>
        <Dialog.Backdrop className="sc-backdrop" />
        <Dialog.Popup className="sc-sheet notes-sheet">
          <div className="sc-dialog-head">
            <Dialog.Title className="sc-dialog-title">Notes on {sourceTitle}</Dialog.Title>
            <Dialog.Close className="icon-btn" aria-label="Close">
              <X size={14} />
            </Dialog.Close>
          </div>
          <SourceNotes kind={kind} sourceId={sourceId} sourceTitle={sourceTitle} emptyHint={emptyHint} startOpen={startOpen} />
        </Dialog.Popup>
      </Dialog.Portal>
    </Dialog.Root>
  );
};
