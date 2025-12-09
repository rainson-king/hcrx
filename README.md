# 华城瑞讯后台管理系统-后端

## 数据库设计规范
- 表名以小写字母开头，使用下划线分隔
- 表名以app_开头的为agent业务表
- 字段以_by 结尾的是后台用户ID比如create_by,update_by,关联 sys_user.id
- 字段以user_id结尾的是前台用户ID,关联 app_user.id


## 运行
```bash
# 进入后端目录

# 如果使用的是MySQL数据库，请执行以下命令安装项目依赖环境
pip3 install -r requirements.txt
# 如果使用的是PostgreSQL数据库，请执行以下命令安装项目依赖环境
pip3 install -r requirements-pg.txt

# 配置环境
在.env.dev文件中配置开发环境的数据库和redis

# 运行sql文件
1.新建数据库huanchengrx(默认，可修改)
2.如果使用的是MySQL数据库，使用命令或数据库连接工具运行sql文件夹下的mysql.sql；如果使用的是PostgreSQL数据库，使用命令或数据库连接工具运行sql文件夹下的pg.sql

# 运行后端
python3 app.py --env=dev
```