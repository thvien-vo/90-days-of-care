import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ago, fullTime, shortTime } from "../src/lib/format";
import { highlight } from "../src/lib/highlight";
import { avatarColor, findPeople, initial, sortStories, splitStaff } from "../src/lib/people";
import { makePath, parsePath } from "../src/lib/route";
import { flush, getToasts, later, UNDO_MS } from "../src/lib/toast";
import { wavePeaks } from "../src/lib/wave";

describe("thời gian", () => {
  const now = "2026-12-25T09:30:00";
  it.each([
    ["2026-12-25T09:29:30", "vừa xong"],
    ["2026-12-25T09:28:00", "2 phút trước"],
    ["2026-12-25T08:01:00", "1 giờ trước"],
    ["2026-12-22T09:30:00", "3 ngày trước"],
    ["2026-12-25T09:31:00", "vừa xong"],
  ])("%s", (since, text) => expect(ago(since, now)).toBe(text));
  it("giờ đầy đủ và giờ ngắn", () => {
    expect(fullTime("2026-12-25T08:05:09")).toBe("08:05:09 ngày 25/12/2026");
    expect(shortTime("2026-12-25T08:05:09", now)).toBe("08:05");
    expect(shortTime("2026-12-24T08:05:09", now)).toBe("24/12");
  });
});

describe("người bệnh", () => {
  const people = ["bà Hoa", "ông Tư", "ông Hai Lúa"].map((name) => ({ name, condition: name === "ông Tư" ? "Đái tháo đường" : "Tăng huyết áp" }));
  const names = (q: string) => findPeople(people, q).map((p) => p.name);
  it("tìm không cần dấu, theo tên hoặc bệnh", () => {
    expect(names("hoa")).toEqual(["bà Hoa"]);
    expect(names("TƯ")).toEqual(["ông Tư"]);
    expect(names("hai lua")).toEqual(["ông Hai Lúa"]);
    expect(names("dai thao")).toEqual(["ông Tư"]);
    expect(names("xyz")).toEqual([]);
    expect(names("  ")).toHaveLength(3);
  });
  it("chữ cái đầu bỏ cách xưng hô", () => {
    expect(["bà Hoa", "Ông Tư", "ông Hai Lúa"].map(initial)).toEqual(["H", "T", "H"]);
  });
  it("màu cố định theo mã, có đủ sáu màu", () => {
    expect(avatarColor(7)).toBe(avatarColor(1));
    expect(new Set([1, 2, 3, 4, 5, 6].map(avatarColor)).size).toBe(6);
  });
  it("hàng ảnh đại diện: Đỏ, Nghi Đỏ, Vàng, chưa gọi, đã xong", () => {
    const hen = { at: "2026-12-25T09:00:00" };
    const all = [1, 2, 3, 4, 5, 6].map((id) => ({ id, today_call: id === 2 || id === 5 ? hen : null }));
    const sorted = sortStories(all, [{ patient_id: 4, level: "vang" }, { patient_id: 6, level: "do" }, { patient_id: 5, level: "nghi_do" }]);
    expect(sorted.map((p) => p.id)).toEqual([6, 5, 4, 2, 1, 3]);
    expect(sorted.filter((p) => p.open).map((p) => p.id)).toEqual([6, 5, 4, 2]);
  });
  it("tách chức danh", () => expect(splitStaff("Điều dưỡng Lan")).toEqual({ role: "Điều dưỡng", name: "Lan" }));
});

describe("tô triệu chứng", () => {
  const marked = (text: string) => highlight(text, ["chóng mặt", "ho"]).filter((p) => p.mark).map((p) => p.text);
  it("tô đúng chỗ và giữ nguyên câu", () => {
    const text = "Mà mấy bữa nay bà chóng mặt, uống thuốc vào là bị.";
    expect(marked(text)).toEqual(["chóng mặt"]);
    expect(highlight(text, ["chóng mặt"]).map((p) => p.text).join("")).toBe(text);
  });
  it("không tô khi phủ định hoặc khi chỉ là một phần của chữ khác", () => {
    expect(marked("Bà không chóng mặt")).toEqual([]);
    expect(marked("Bà không còn bị chóng mặt nữa")).toEqual([]);
    expect(marked("Bà Hoa cho cháu")).toEqual([]);
  });
});

it("địa chỉ có dấu đi và về như nhau", () => {
  expect(parsePath(makePath("tin-hieu-thuoc", "Thuốc A", "chóng mặt"))).toEqual(["tin-hieu-thuoc", "Thuốc A", "chóng mặt"]);
  expect(parsePath("/%E0%A4%A")).toEqual(["khong-co-trang-nay"]);
});

it("thanh sóng lấy từ âm thanh thật, chỉ trong đoạn cần nghe", () => {
  const samples = new Float32Array(1000).fill(0.9, 0, 500).fill(0.1, 500, 750).fill(0.2, 750, 1000);
  const peaks = wavePeaks(samples, 1000, 500, 1000, 2);
  expect(peaks[0]).toBeCloseTo(0.5);
  expect(peaks[1]).toBe(1);
  expect(wavePeaks(new Float32Array(10), 1000, 0, 10, 2)).toEqual([0, 0]);
});

describe("hoàn tác", () => {
  beforeEach(() => void vi.useFakeTimers());
  afterEach(() => {
    vi.runAllTimers();
    vi.useRealTimers();
  });
  function start() {
    const commit = vi.fn();
    const undo = vi.fn();
    later("Đã ghi nhận", commit, undo);
    return { commit, undo, press: getToasts().at(-1)!.undo! };
  }
  it("không bấm thì gửi đúng một lần", () => {
    const { commit, undo } = start();
    vi.advanceTimersByTime(UNDO_MS - 1);
    expect(commit).not.toHaveBeenCalled();
    vi.advanceTimersByTime(1);
    flush();
    expect(commit).toHaveBeenCalledTimes(1);
    expect(undo).not.toHaveBeenCalled();
  });
  it("bấm Hoàn tác thì không gửi gì", () => {
    const { commit, undo, press } = start();
    press();
    vi.advanceTimersByTime(UNDO_MS * 2);
    flush();
    expect(commit).not.toHaveBeenCalled();
    expect(undo).toHaveBeenCalledTimes(1);
  });
  it("rời trang thì gửi ngay, không gửi lại", () => {
    const { commit, undo, press } = start();
    flush();
    press();
    vi.advanceTimersByTime(UNDO_MS * 2);
    expect(commit).toHaveBeenCalledTimes(1);
    expect(undo).not.toHaveBeenCalled();
  });
});
