import { PageHead } from "../components/PageHead";
import { SearchBox } from "../components/SearchBox";

export function TimKiem() {
  return (
    <div className="feed">
      <PageHead title="Tìm người bệnh" />
      <SearchBox open />
    </div>
  );
}
