"use client";
import { useEffect, useRef, useState } from "react";
import { Button } from "./button";

let ask: ((q: Question) => Promise<boolean>) | null = null;
type Question = { title: string; text: string; yes: string };
export const confirmAction = (q: Question) => (ask ? ask(q) : Promise.resolve(false));

export function ConfirmHost() {
  const box = useRef<HTMLDialogElement>(null);
  const done = useRef<(v: boolean) => void>(() => {});
  const [q, setQ] = useState<Question | null>(null);
  useEffect(() => {
    ask = (next) =>
      new Promise((resolve) => {
        done.current = resolve;
        setQ(next);
        box.current?.showModal();
      });
    return () => {
      ask = null;
    };
  }, []);
  const answer = (v: boolean) => {
    done.current(v);
    done.current = () => {};
    box.current?.close();
  };
  return (
    <dialog ref={box} className="dialog glass" aria-labelledby="ask-title" onClose={() => answer(false)}>
      <h2 id="ask-title">{q?.title}</h2>
      <p>{q?.text}</p>
      <div className="row end">
        <Button variant="outline" onClick={() => answer(false)}>Cancel</Button>
        <Button onClick={() => answer(true)}>{q?.yes}</Button>
      </div>
    </dialog>
  );
}
