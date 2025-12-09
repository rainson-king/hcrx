-- 2025-11-28 15:16:00 添加生成报告进度状态字段
ALTER TABLE "public"."app_report"
  ADD COLUMN "progress_status" int2 NOT NULL DEFAULT 0;

COMMENT ON COLUMN "public"."app_report"."progress_status" IS '生成报告进度状态，范围0-100';