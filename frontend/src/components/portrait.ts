/** Hình người bệnh theo cách xưng hô, đổi nét mặt khi kể triệu chứng. */
export function portrait(name: string, unwell: boolean): string {
  return `/hinh/${name.startsWith("ông") ? "ong" : "ba-hoa"}-${unwell ? "met" : "vui"}.svg`;
}
