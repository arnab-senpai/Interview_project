import { Suspense, lazy, useMemo } from "react";
import type { InteractiveLessonData } from "../../api/interactive";
import type { SceneSpec } from "../../api/prep";
import { renderMarkdown } from "../../utils/markdown";
import { TaskCard } from "../build/LessonParts";
import CodeBlock from "../CodeBlock";
import { ExampleReplay } from "./Replay";

const ConceptScene = lazy(() => import("../chapter/ConceptScene"));

/** A step's Markdown, whose ```replay, ```scene and ```task blocks place the pictures and the things to do. */
export function LessonText({ text, lesson, scenes }: { text: string; lesson: InteractiveLessonData; scenes: Record<string, SceneSpec> }) {
  const body = useMemo(
    () =>
      renderMarkdown(text, {
        code: (code, lang, key) => {
          const id = code.trim();
          const example = lang === "replay" && lesson.examples.find((e) => e.id === id);
          if (example) return <ExampleReplay key={key} example={example} />;
          if (lang === "scene" && scenes[id]) {
            return (
              <Suspense key={key} fallback={<div className="learn-loading">Loading picture…</div>}>
                <ConceptScene spec={scenes[id]} />
              </Suspense>
            );
          }
          if (lang === "task") return <TaskCard key={key} id={id} />;
          return <CodeBlock key={key} code={code} lang={lang} />;
        },
      }),
    [text, lesson, scenes],
  );
  return <div className="build-prose build-lesson">{body}</div>;
}
