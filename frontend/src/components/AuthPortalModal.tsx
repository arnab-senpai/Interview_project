import React from "react";
import { Dialog } from "@base-ui/react/dialog";
import { X } from "lucide-react";
import type { AuthSessionResponse } from "../api/client";
import { AuthForm, type AuthMode } from "./AuthForm";

interface AuthPortalModalProps {
  open: boolean;
  onClose: () => void;
  onAuthenticated: (session: AuthSessionResponse) => void;
  /** Which form shows when the dialog opens: "register" for "Save your progress". */
  initialMode?: AuthMode;
}

/** The sign-in form in a dialog, for a guest who wants to keep their progress. */
export const AuthPortalModal: React.FC<AuthPortalModalProps> = ({ open, onClose, onAuthenticated, initialMode = "login" }) => (
  <Dialog.Root open={open} onOpenChange={(o) => !o && onClose()}>
    <Dialog.Portal>
      <Dialog.Backdrop className="sc-backdrop" />
      <Dialog.Popup className="sc-dialog auth-dialog">
        <div className="sc-dialog-head">
          <div>
            <Dialog.Title className="sc-dialog-title">{initialMode === "register" ? "Save your progress" : "Sign in"}</Dialog.Title>
            <Dialog.Description className="sc-dialog-sub">An account keeps your plan, notes and review cards on every device.</Dialog.Description>
          </div>
          <Dialog.Close className="icon-btn" aria-label="Close">
            <X size={14} />
          </Dialog.Close>
        </div>
        <AuthForm key={initialMode} idPrefix="dialog-auth" initialMode={initialMode} onAuthenticated={onAuthenticated} />
      </Dialog.Popup>
    </Dialog.Portal>
  </Dialog.Root>
);
