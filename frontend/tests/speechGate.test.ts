import { expect, test } from "vitest";
import { END_MS, PAUSE_MS, SpeechGate, type GateEvent } from "../src/lib/speechGate";

const STEP = 20;

function run(gate: SpeechGate, level: number, ms: number): GateEvent[] {
  const events: GateEvent[] = [];
  for (let t = 0; t < ms; t += STEP) {
    const event = gate.feed(level, STEP);
    if (event) events.push(event);
  }
  return events;
}

test("nói rồi ngừng: chuyển chữ trước, chờ thêm rồi mới coi là xong", () => {
  const gate = new SpeechGate();
  expect(run(gate, 0.002, 1000)).toEqual([]);
  expect(run(gate, 0.1, 1000)).toEqual(["bat_dau"]);
  expect(run(gate, 0.002, END_MS)).toEqual(["tam_ngung", "xong"]);
});

test("ngắt giữa câu rồi nói tiếp thì không bị cắt", () => {
  const gate = new SpeechGate();
  run(gate, 0.1, 1000);
  expect(run(gate, 0.002, PAUSE_MS + 200)).toEqual(["tam_ngung"]);
  expect(run(gate, 0.1, 1000)).toEqual([]);
  expect(run(gate, 0.002, END_MS)).toEqual(["tam_ngung", "xong"]);
});

test("không nói gì, hoặc chỉ có tiếng động ngắn, thì báo không nói", () => {
  expect(run(new SpeechGate(), 0.002, 8000)).toEqual(["khong_noi"]);
  const gate = new SpeechGate();
  expect(run(gate, 0.2, 60)).toEqual([]);
  expect(run(gate, 0.002, 8000 - 60)).toEqual(["khong_noi"]);
});

test("nói tiếp sau khi ngắt thì bản chữ lấy trước không còn dùng được", () => {
  const gate = new SpeechGate();
  run(gate, 0.1, 1000);
  run(gate, 0.002, PAUSE_MS + 100);
  expect(gate.paused).toBe(true);
  run(gate, 0.1, 200);
  expect(gate.paused).toBe(false);
});
