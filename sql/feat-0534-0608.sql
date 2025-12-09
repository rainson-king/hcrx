-- 增加字段
ALTER TABLE IF EXISTS public.sys_user
    ADD COLUMN union_id character varying(64) DEFAULT NULL::character varying;