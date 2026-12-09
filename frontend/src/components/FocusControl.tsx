import React, { useEffect } from "react";
import { Popover } from "@base-ui/react/popover";
import { Slider } from "@base-ui/react/slider";
import { Switch } from "@base-ui/react/switch";
import { CloudRain, Headphones, Music2, Pause, Play, Volume1, Volume2, VolumeX } from "lucide-react";
import { applyFocusPrefs, toggleFocus, useFocusPlaying } from "../audio/focusPlayer";
import { setFocusPrefs, useFocusPrefs } from "../utils/focusPrefs";

/**
 * Header control for long sessions: generated lofi beats and rain, plus the
 * moving contour background. Off until the learner presses Play; volume, layers
 * and the background choice are remembered.
 */
export const FocusControl: React.FC = () => {
  const prefs = useFocusPrefs();
  const playing = useFocusPlaying();

  useEffect(() => applyFocusPrefs(prefs), [prefs]);

  const VolIcon = prefs.volume === 0 ? VolumeX : prefs.volume < 0.5 ? Volume1 : Volume2;
  const nothingOn = !prefs.beats && !prefs.rain;

  return (
    <Popover.Root>
      <Popover.Trigger
        className={`icon-btn focus-trigger ${playing ? "active" : ""}`}
        aria-label={playing ? "Focus sound is playing. Open focus settings" : "Focus sound and background"}
        title="Focus sound and background (M plays or pauses)"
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
              <Popover.Title className="focus-title">Focus sound</Popover.Title>
              <Popover.Description className="focus-desc">
                Lofi beats and rain, played live in your browser. Nothing is streamed or recorded, so it works offline.
              </Popover.Description>
            </div>

            <button className="focus-play" onClick={() => void toggleFocus()} disabled={nothingOn && !playing} aria-pressed={playing}>
              {playing ? <Pause size={15} /> : <Play size={15} />}
              <span>{playing ? "Pause" : "Play"}</span>
              <kbd className="badge">M</kbd>
            </button>

            <div className="focus-layers" role="group" aria-label="Sound layers">
              <button className="chip-btn" aria-pressed={prefs.beats} data-active={prefs.beats} onClick={() => setFocusPrefs({ beats: !prefs.beats })}>
                <Music2 size={13} /> Beats
              </button>
              <button className="chip-btn" aria-pressed={prefs.rain} data-active={prefs.rain} onClick={() => setFocusPrefs({ rain: !prefs.rain })}>
                <CloudRain size={13} /> Rain
              </button>
            </div>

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

            <hr className="focus-rule" />

            <label className="focus-switch-row">
              <span>
                <span className="focus-switch-label">Moving background</span>
                <span className="focus-desc">Survey contours drift slowly and bend around your pointer. Stays still if your system reduces motion.</span>
              </span>
              <Switch.Root className="focus-switch" checked={prefs.ambient} onCheckedChange={(on) => setFocusPrefs({ ambient: on })}>
                <Switch.Thumb className="focus-switch-thumb" />
              </Switch.Root>
            </label>
          </Popover.Popup>
        </Popover.Positioner>
      </Popover.Portal>
    </Popover.Root>
  );
};
