ALTER TABLE app_user
ADD COLUMN business_report_count INT NOT NULL DEFAULT 0;
COMMENT ON COLUMN app_user.business_report_count IS '工商报告次数';

ALTER TABLE "public"."app_report"
ADD COLUMN "templateId" int4;
COMMENT ON COLUMN "public"."app_report"."templateid" IS '报告模版ID';

ALTER TABLE "public"."app_report"
  ADD COLUMN "report_analysis" jsonb;
COMMENT ON COLUMN "public"."app_report"."report_analysis" IS '报告分析结果';