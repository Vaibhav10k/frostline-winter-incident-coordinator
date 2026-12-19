import { FlaskConical } from "lucide-react";

import { USING_MOCK_API } from "@/services";

export function MockBanner() {
  if (!USING_MOCK_API) return null;
  return (
    <div className="flex items-center justify-center gap-2 bg-priority-medium/15 px-4 py-1.5 text-center text-xs font-medium text-priority-medium">
      <FlaskConical className="size-3.5 shrink-0" />
      <span>Mock data mode: sample incidents only, changes reset on reload.</span>
    </div>
  );
}
