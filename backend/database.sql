-- ADR 上报与因果评价系统 建表脚本
-- MySQL 8.0 / utf8mb4
-- 执行方式：mysql -u root -p < database.sql

CREATE DATABASE IF NOT EXISTS adr_system
  DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE adr_system;

-- 1. 用户表
CREATE TABLE IF NOT EXISTS sys_user (
  id             BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  username       VARCHAR(50)  NOT NULL COMMENT '登录名',
  password_hash  VARCHAR(255) NOT NULL COMMENT '密码BCrypt加盐哈希',
  real_name      VARCHAR(50)  DEFAULT NULL COMMENT '姓名(内部人员，非患者)',
  role           TINYINT      NOT NULL DEFAULT 1 COMMENT '角色:1上报员 2药师 3管理员',
  status         TINYINT      NOT NULL DEFAULT 1 COMMENT '状态:1启用 0禁用',
  created_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='系统用户表';

-- 2. ADR 事件报告表
CREATE TABLE IF NOT EXISTS adr_report (
  id             BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  report_no      VARCHAR(32)  NOT NULL COMMENT '报告编号,如 ADR-2026-0001',
  patient_code   VARCHAR(64)  NOT NULL COMMENT '患者脱敏编号,如 P0023(禁真实身份信息)',
  patient_gender TINYINT      NOT NULL DEFAULT 0 COMMENT '性别:0未知 1男 2女',
  patient_age    SMALLINT     DEFAULT NULL COMMENT '年龄',
  drug_name      VARCHAR(100) NOT NULL COMMENT '可疑药品名称',
  drug_batch     VARCHAR(50)  DEFAULT NULL COMMENT '药品批号',
  reaction_desc  TEXT         NOT NULL COMMENT '不良反应描述',
  onset_date     DATE         NOT NULL COMMENT '反应发生日期',
  outcome        TINYINT      NOT NULL DEFAULT 1 COMMENT '转归:1治愈 2好转 3未好转 4有后遗症 5死亡',
  reporter_id    BIGINT       NOT NULL COMMENT '上报人ID',
  created_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_report_no (report_no),
  KEY idx_drug (drug_name),
  KEY idx_onset (onset_date),
  KEY idx_reporter (reporter_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='ADR事件报告主表';

-- 3. Naranjo 因果评价表
CREATE TABLE IF NOT EXISTS naranjo_assessment (
  id           BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  report_id    BIGINT       NOT NULL COMMENT '所属报告ID',
  assessor_id  BIGINT       NOT NULL COMMENT '评价人ID',
  q1           TINYINT      NOT NULL COMMENT 'Q1 既往有确定性报道 1是2否3不知道',
  q2           TINYINT      NOT NULL COMMENT 'Q2 反应出现在给药之后',
  q3           TINYINT      NOT NULL COMMENT 'Q3 停药或给拮抗剂后好转',
  q4           TINYINT      NOT NULL COMMENT 'Q4 再次给药后反应重现',
  q5           TINYINT      NOT NULL COMMENT 'Q5 存在其他可单独致病原因',
  q6           TINYINT      NOT NULL COMMENT 'Q6 给安慰剂后反应重现',
  q7           TINYINT      NOT NULL COMMENT 'Q7 体液中有毒浓度证据',
  q8           TINYINT      NOT NULL COMMENT 'Q8 增量加重/减量减轻',
  q9           TINYINT      NOT NULL COMMENT 'Q9 既往有类似反应',
  q10          TINYINT      NOT NULL COMMENT 'Q10 有客观证据证实',
  total_score  SMALLINT     NOT NULL COMMENT '总分,范围-4~13,由计分函数计算',
  grade        TINYINT      NOT NULL COMMENT '分级:1肯定 2很可能 3可能 4可疑',
  comment      VARCHAR(500) DEFAULT NULL COMMENT '评价备注',
  created_at   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_report (report_id),
  KEY idx_grade (grade)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Naranjo因果评价表(保留多次评价历史)';

-- 4. 操作日志表
CREATE TABLE IF NOT EXISTS operation_log (
  id            BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
  operator_id   BIGINT       NOT NULL COMMENT '操作人ID',
  operator_name VARCHAR(50)  NOT NULL COMMENT '操作人姓名(冗余,防改名丢历史)',
  module        VARCHAR(50)  NOT NULL COMMENT '模块:report/assessment/auth',
  operation     VARCHAR(100) NOT NULL COMMENT '操作描述,如"修改评价评分"',
  target_type   VARCHAR(50)  DEFAULT NULL COMMENT '对象类型',
  target_id     BIGINT       DEFAULT NULL COMMENT '对象ID',
  detail        TEXT         DEFAULT NULL COMMENT '变更详情,如"总分5→8,分级可能→很可能"',
  ip            VARCHAR(50)  DEFAULT NULL COMMENT '操作IP',
  created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_operator (operator_id),
  KEY idx_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='关键操作日志表';
