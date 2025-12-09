-- 增加是否扣费字段
ALTER TABLE IF EXISTS public.app_report
    ADD COLUMN cost_report_count smallint NOT NULL DEFAULT 1;

-- 增加会话类型字段
ALTER TABLE app_chat_session
ADD COLUMN type VARCHAR(32) NOT NULL DEFAULT 'NORMAL';

-- 给数据库商品表中30天和365天的商品增加 special属性
-- 增加供应商根节点
-- 增加 参数配置 sys.partner.parent_dept_id


-- 报告状态
update app_report set status=1 where status=2 and extend->'biddingAnalysis' is not null;

-- 增加供应商产品tag