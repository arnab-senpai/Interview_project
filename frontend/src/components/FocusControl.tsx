import React, { useEffect } from "react";
import { Popover } from "@base-ui/react/popover";
import { Slider } from "@base-ui/react/slider";
import { Headphones, Pause, Play, Volume1, Volume2, VolumeX } from "lucide-react";
import { applyFocusPrefs, toggleFocus, useFocusPlaying } from "../audio/focusPlayer";
import { setFocusPrefs, useFocusPrefs } from "../utils/focusPrefs";

/**
 * Header control for long sessions: generated lofi beats. Off until the learner
 * presses Play; the volume is remembered.
 */
export const FocusControl: React.FC = () => {
  const prefs = useFocusPrefs();
  const playing = useFocusPlaying();

  useEffect(() => applyFocusPrefs(prefs), [prefs]);

  const VolIcon = prefs.volume === 0 ? VolumeX : prefs.volume < 0.5 ? Volume1 : Volume2;

  return (
    <Popover.Root>
      <Popover.Trigger
        className={`icon-btn focus-trigger ${playing ? "active" : ""}`}
        aria-label={playing ? "Focus music is playing. Open focus music" : "Focus music"}
        title="Focus music (M plays or pauses)"
      >
        {playing ? (
          <span className="eq-bars" aria-hidden="true">
            <i />
            <i />
            <i />
          </span>
        ) : (
          <Headphones size={13} />
        )}
        <span className="hide-narrow">Focus</span>
      </Popover.Trigger>
      <Popover.Portal>
        <Popover.Positioner side="bottom" align="end" sideOffset={8} className="focus-pos">
          <Popover.Popup className="focus-pop">
            <div className="focus-head">
              <Popover.Title className="focus-title">Focus music</Popover.Title>
              <Popover.Description className="focus-desc">
                Lofi beats, played live in your browser. Nothing is streamed or recorded, so it works offline.
              </Popover.Description>
            </div>

            <button className="focus-play" onClick={() => void toggleFocus()} aria-pressed={playing}>
              {playing ? <Pause size={15} /> : <Play size={15} />}
              <span>{playing ? "Pause" : "Play"}</span>
              <kbd className="badge">M</kbd>
            </button>

            <div className="focus-vol">
              <button
                className="icon-btn"
                aria-label={prefs.volume === 0 ? "Unmute" : "Mute"}
                onClick={() => setFocusPrefs({ volume: prefs.volume === 0 ? 0.55 : 0 })}
              >
                <VolIcon size={13} />
              </button>
              <Slider.Root
                className="focus-slider"
                value={Math.round(prefs.volume * 100)}
                onValueChange={(v) => setFocusPrefs({ volume: (Array.isArray(v) ? v[0] : v) / 100 })}
                min={0}
                max={100}
                step={5}
              >
                <Slider.Control className="focus-slider-control">
                  <Slider.Track className="focus-slider-track">
                    <Slider.Indicator className="focus-slider-fill" />
                    <Slider.Thumb className="focus-slider-thumb" aria-label="Volume" />
                  </Slider.Track>
                </Slider.Control>
              </Slider.Root>
            </div>

          </Popover.Popup>
        </Popover.Positioner>
      </Popover.Portal>
    </Popover.Root>
  );
};
