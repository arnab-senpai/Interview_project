import React from "react";
import { Popover } from "@base-ui/react/popover";
import { toggleFocus, useFocusPlaying } from "../audio/focusPlayer";

export type ThemeChoice = "light" | "dark" | null;

const THEMES: Array<{ key: string; label: string; value: ThemeChoice }> = [
  { key: "light", label: "Light", value: "light" },
  { key: "dark", label: "Dark", value: "dark" },
  { key: "system", label: "System", value: null },
];

interface DisplayMenuProps {
  theme: ThemeChoice;
  onTheme: (choice: ThemeChoice) => void;
  onShortcuts: () => void;
  /** Header items the phone has no room for: they show in this menu there. Null when signed out. */
  account: { label: string; onOpen: () => void } | null;
  onFeedback: (() => void) | null;
}

/** "Aa" in the header: the theme and the shortcut list, plus focus music and the account on phones. */
export const DisplayMenu: React.FC<DisplayMenuProps> = ({ theme, onTheme, onShortcuts, account, onFeedback }) => {
  const playing = useFocusPlaying();
  return (
    <Popover.Root>
      <Popover.Trigger className="top-tool" aria-label="Display and settings" title="Theme and shortcuts">
        Aa
      </Popover.Trigger>
      <Popover.Portal>
        <Popover.Positioner side="bottom" align="end" sideOffset={8} className="focus-pos">
          <Popover.Popup className="aa-pop" aria-label="Display and settings">
            <div role="group" aria-labelledby="aa-theme-title">
              <h2 id="aa-theme-title">Theme</h2>
              <div className="aa-theme">
                {THEMES.map((t) => (
                  <button key={t.key} aria-pressed={theme === t.value} onClick={() => onTheme(t.value)}>
                    {t.label}
                  </button>
                ))}
              </div>
            </div>
            <div className="aa-list">
              {account && (
                <button className="only-narrow" onClick={() => void toggleFocus()}>
                  {playing ? "Pause focus music" : "Play focus music"}
                </button>
              )}
              {onFeedback && (
                <Popover.Close className="only-narrow" onClick={onFeedback}>
                  Feedback
                </Popover.Close>
              )}
              {account && (
                <Popover.Close className="only-narrow" onClick={account.onOpen}>
                  {account.label}
                </Popover.Close>
              )}
              <Popover.Close onClick={onShortcuts}>
                Keyboard shortcuts <span aria-hidden="true">?</span>
              </Popover.Close>
            </div>
          </Popover.Popup>
        </Popover.Positioner>
      </Popover.Portal>
    </Popover.Root>
  );
};
