export type { ReviewView, ReviewHistory, CorrectionRequest, EditableFields } from "@/types/api";
export type ReviewField = import("@/types/api").CorrectionRequest["confirmed_fields"][number];
export type ReviewAction = "validate" | "revalidate" | "reject" | "reopen";
