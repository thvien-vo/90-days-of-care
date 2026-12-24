import type { ReactNode } from "react";
import { Icon } from "./Icon";
import { Link } from "./Link";
import { StaffMenu } from "./StaffMenu";

/** Tiêu đề trang. Màn hình hẹp có thêm nút tìm và người trực, vì không có cột phải và menu trái. */
export function PageHead({ title, back, children }: { title: string; back?: string; children?: ReactNode }) {
  return (
    <div className="hd">
      <div className="hd-row">
        {back && (
          <Link to={back} className="ico" aria-label="Quay lại">
            <Icon name="back" />
          </Link>
        )}
        <h1>{title}</h1>
        <div className="hd-tools">
          <Link to="/tim" className="ico" aria-label="Tìm người bệnh">
            <Icon name="search" />
          </Link>
          <StaffMenu compact />
        </div>
      </div>
      {children}
    </div>
  );
}
